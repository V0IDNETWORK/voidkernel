#!/usr/bin/env python3
"""VOID PKG CLI: preserved VPM backends plus owned modular collections and package verification."""
import argparse
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import vpm

CATALOG = Path(__file__).with_name('collections.json')
STATE = Path('/var/lib/void-vpk')


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate JSON key')
    return result


def identifiers(values, allow_empty=False):
    if not isinstance(values, list):
        raise ValueError('expected a list of identifiers')
    if values or not allow_empty:
        vpm.checked_packages(values)
    if len(values) != len(set(values)):
        raise ValueError('duplicate identifier')
    return set(values)


def catalog(path=CATALOG):
    data = json.loads(path.read_text(), object_pairs_hook=unique_object)
    if (not isinstance(data, dict) or type(data.get('schema_version')) is not int or data['schema_version'] != 1
            or not isinstance(data.get('collections'), dict) or not data['collections']
            or not isinstance(data.get('profiles'), dict) or not data['profiles']
            or not isinstance(data.get('scope'), str) or not data['scope'].strip()
            or not isinstance(data.get('limits'), list)
            or any(not isinstance(limit, str) or not limit.strip() for limit in data['limits'])):
        raise ValueError('unsupported collection catalog')
    for kind in ('collections', 'profiles'):
        for name, entry in data[kind].items():
            if (not vpm.PACKAGE.fullmatch(name) or not isinstance(entry, dict)
                    or not isinstance(entry.get('title'), str) or not entry['title'].strip()):
                raise ValueError('invalid catalog entry: '+name)
    for name, value in data['collections'].items():
        if not isinstance(value.get('removable'), bool):
            raise ValueError('invalid collection metadata')
        if name in ('system.base', 'desktop.plasma') and value['removable']:
            raise ValueError('protected collection cannot be removable: '+name)
        identifiers(value.get('packages'))
    for profile in data['profiles'].values():
        if not identifiers(profile.get('collections')) <= data['collections'].keys():
            raise ValueError('profile references an unknown collection')
    return data


def expand(data, kind, names):
    if not names:
        raise ValueError('at least one collection/profile is required')
    groups = []
    for name in names:
        if name not in data[kind]:
            raise ValueError('unknown '+kind+': '+name)
        groups += data['profiles'][name]['collections'] if kind == 'profiles' else [name]
    groups = sorted(set(groups))
    return groups, sorted({p for name in groups for p in data['collections'][name]['packages']})


def remove_candidates(data, state, groups):
    active = state['collections']
    if any(not data['collections'][name]['removable'] for name in groups):
        raise ValueError('base system/desktop collections cannot be removed as a group')
    if any(name not in active for name in groups):
        raise ValueError('collection is not managed by vpk; pre-existing packages will not be removed')
    requested = {p for name in groups for p in active[name]['acquired']}
    retained = {p for name, entry in active.items() if name not in groups for p in entry['packages']}
    return sorted(requested - retained)


def validate_state(data, state):
    if (not isinstance(state, dict) or type(state.get('schema_version')) is not int or state['schema_version'] != 1
            or state.get('status') != 'idle' or 'pending' in state
            or not isinstance(state.get('collections'), dict)):
        raise ValueError('invalid or incomplete collection transaction')
    active = state['collections']
    acquired = set()
    for name, entry in active.items():
        definition = data['collections'].get(name)
        if not definition or not isinstance(entry, dict):
            raise ValueError('unknown or invalid managed collection: '+name)
        members = identifiers(entry.get('packages'))
        if (members != set(definition['packages']) or
                entry.get('removable', definition['removable']) is not definition['removable']):
            raise ValueError('collection definition changed: '+name)
        owned = identifiers(entry.get('acquired'), allow_empty=True)
        if not owned <= members or owned & acquired:
            raise ValueError('invalid package ownership: '+name)
        acquired.update(owned)

    # Only legacy journals without profile history can imply individual selections.
    if 'selections' not in state:
        previous = state.get('last_transaction', {})
        if (not isinstance(previous, dict) or previous.get('kind') == 'profiles'
                or any('removable' in entry for entry in active.values())):
            raise ValueError('missing selections')
    selections = state.setdefault('selections', {'collections/'+name: [name] for name in active})
    if not isinstance(selections, dict):
        raise ValueError('invalid selections')
    referenced = set()
    for key, groups in selections.items():
        kind, _, name = key.partition('/')
        if kind not in ('profiles', 'collections') or name not in data[kind]:
            raise ValueError('unknown selection: '+key)
        expected, _ = expand(data, kind, [name])
        if identifiers(groups) != set(expected) or not set(expected) <= active.keys():
            raise ValueError('selection membership changed: '+key)
        referenced.update(expected)
    # Base and desktop remain managed after detaching their last profile.
    if any(data['collections'][name]['removable'] for name in active.keys() - referenced):
        raise ValueError('unreferenced removable collection')


def read_state(path, data=None):
    if data is None:
        data = catalog()
    try:
        state = json.loads(path.read_text(), object_pairs_hook=unique_object)
        validate_state(data, state)
    except FileNotFoundError:
        return dict(schema_version=1, status='idle', collections={}, selections={})
    except ValueError as error:
        raise RuntimeError(f'collection state requires manual reconciliation; inspect {path}: {error}') from error
    return state


def inventory():
    return identifiers(vpm.invoke(['pacman', '-Qq'], True, 60).splitlines())


def selection_status(data, kind, names):
    groups, desired = expand(data, kind, names)
    vpm.target_guard()
    installed = inventory()
    ownership = dict(status='private')
    if os.geteuid() == 0:
        try:
            state = read_state(STATE/'collections.json', data)
        except PermissionError:
            pass
        except RuntimeError:
            ownership = dict(status='requires_reconciliation')
        else:
            selected = sorted(key for key, members in state['selections'].items() if set(groups).intersection(members))
            owned = {p for entry in state['collections'].values() for p in entry['acquired']}
            ownership = dict(status='available', selections=selected, acquired=sorted(owned.intersection(desired)))
    return dict(collections=groups, desired=desired, installed=sorted(installed.intersection(desired)),
                missing=sorted(set(desired) - installed), ownership=ownership)


def change_plan(data, state, kind, action, names):
    groups, packages = expand(data, kind, names)
    selections = state['selections'].copy()
    if action == 'install':
        for name in names:
            selections[kind+'/'+name] = expand(data, kind, [name])[0]
    elif action == 'remove':
        if kind == 'collections' and any(not data['collections'][name]['removable'] for name in groups):
            raise ValueError('base system/desktop collections cannot be removed')
        detached = set()
        for name in set(names):
            key = kind+'/'+name
            if key not in selections:
                raise ValueError('no matching vpk selection; pre-existing packages are protected: '+name)
            detached.update(selections.pop(key))
        retained = {group for members in selections.values() for group in members}
        groups = sorted(g for g in detached-retained if data['collections'][g]['removable'])
        packages = remove_candidates(data, state, groups)
    else:
        raise ValueError('unsupported collection change')
    return groups, packages, selections


def collection_change(data, kind, action, names, preview=False, executor=None):
    expand(data, kind, names)  # Refuse unknown identifiers before entering the transaction lock.
    path = STATE/'collections.json'
    if preview:
        # Removal needs a local ownership journal. Read it without making directories or taking a write lock.
        state = read_state(path, data) if action == 'remove' else {'selections': {}}
        groups, packages, _ = change_plan(data, state, kind, action, names)
        return dict(action=action, collections=groups, requested_packages=packages,
            scope='preview only; installed state, dependencies and signatures are checked when applying',
            removal='only acquired packages with no remaining references; no cascade')
    with vpm.locked_source('arch') as journal:
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        state = read_state(path, data)
        original = copy.deepcopy(state)
        groups, packages, selections = change_plan(data, state, kind, action, names)
        before = inventory()
        desired = set(packages)
        if action == 'install':
            packages = sorted(desired - before)
        else:
            packages = sorted(desired & before)
        state.update(status='started', pending=dict(id=uuid.uuid4().hex, action=action,
            kind=kind, names=names, collections=groups, packages=packages, timestamp=datetime.now(timezone.utc).isoformat()))
        vpm.write_record(path, state)
        try:
            if packages:
                arguments = {} if executor is None else dict(executor=executor)
                record = vpm.run_locked(journal, 'arch', 'install' if action == 'install' else 'remove-exact', packages, **arguments)
                state['pending']['vpm_transaction'] = record['id']
            after = inventory()
            removed = before - after
            if removed - (desired if action == 'remove' else set()):
                raise RuntimeError('unexpected package removal; inspect package inventory')
            if action == 'install':
                if not desired <= after:
                    raise RuntimeError('requested packages absent after install')
                # Repair missing members without taking ownership of previous user packages.
                known = {p for entry in state['collections'].values() for p in entry['packages']}
                new = set(packages) - known
                for name in groups:
                    definition = data['collections'][name]
                    members = definition['packages']
                    old = state['collections'].get(name, {}).get('acquired', [])
                    owned = sorted(set(old) | new.intersection(members))
                    state['collections'][name] = dict(packages=members, acquired=owned, removable=definition['removable'])
                    new.difference_update(members)
            else:
                if desired & after:
                    raise RuntimeError('requested removals remain installed')
                # Transfer shared package ownership when its original collection is removed.
                orphaned = {p for name in groups for p in state['collections'][name]['acquired']} - desired
                for name in groups:
                    del state['collections'][name]
                for package in sorted(orphaned):
                    for entry in state['collections'].values():
                        if package in entry['packages']:
                            entry['acquired'] = sorted(set(entry['acquired']) | {package})
                            break
            state.update(status='idle', selections=selections, last_transaction=state.pop('pending'))
            vpm.write_record(path, state)
        except vpm.TransactionCancelled:
            original['last_transaction'] = dict(state['pending'], state='cancelled')
            vpm.write_record(path, original)
            raise
        except BaseException:
            state['status'] = 'interrupted'
            vpm.write_record(path, state)
            raise
        return state


def main():
    if len(sys.argv) > 1 and sys.argv[1] not in {'collection', 'profile', 'verify', 'repo', '-h', '--help'}:
        return vpm.main()
    parser = argparse.ArgumentParser(prog='vpk', description=__doc__, epilog=(
        'Package commands inherited from VPM include search, list, info, install, remove, update, upgrade, '
        'doctor, history, mirror, list-sources, env and run. Use vpm --help for source selection. '
        'Native full updates require a read-only snapshot on installed VOID systems.'))
    sub = parser.add_subparsers(dest='area', required=True)
    for name in ('collection', 'profile'):
        command = sub.add_parser(name, help='list, inspect, check status, install or remove a '+name)
        command.add_argument('action', choices=['list','info','status','install','remove'])
        command.add_argument('names', nargs='*')
        command.add_argument('--plan', action='store_true', help='preview without changes; removal reads the private ownership journal using sudo')
    verify = sub.add_parser('verify', help='check installed package files against pacman metadata')
    verify.add_argument('packages', nargs='+')
    repo = sub.add_parser('repo', help='show configured native repositories and package signature policy')
    repo.add_argument('action', choices=['list'])
    if len(sys.argv) == 1:
        parser.print_help()
        return
    args = parser.parse_args()
    try:
        if args.area == 'verify':
            vpm.target_guard()
            print(vpm.invoke(['pacman','-Qkk',*vpm.checked_packages(args.packages)], True, 300))
        elif args.area == 'repo':
            print(json.dumps(dict(backend='Pacman/libalpm', repositories=vpm.signature_guard(),
                curated_void_repositories='Planned; not deployed'), indent=2))
        else:
            data = catalog()
            kind = 'collections' if args.area == 'collection' else 'profiles'
            if args.action == 'list':
                print(json.dumps(dict(scope=data['scope'], entries=data[kind], limits=data['limits']), indent=2))
            elif args.action == 'info':
                groups, packages = expand(data, kind, args.names)
                print(json.dumps(dict(collections=groups, packages=packages, state='definition; not an installation claim'),indent=2))
            elif args.action == 'status':
                print(json.dumps(selection_status(data, kind, args.names), indent=2))
            else:
                print(json.dumps(collection_change(data, kind, args.action, args.names, args.plan), indent=2))
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f'VOID PKG: {error}\n')


if __name__ == '__main__':
    main()
