#!/usr/bin/env python3
"""VOID PKG CLI: preserved VPM backends plus owned modular collections and package verification."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import uuid
import vpm

CATALOG = Path(__file__).with_name('collections.json')
STATE = Path('/var/lib/void-vpk')


def catalog(path=CATALOG):
    data = json.loads(path.read_text())
    if data.get('schema_version') != 1 or not isinstance(data.get('collections'), dict) or not isinstance(data.get('profiles'), dict):
        raise ValueError('unsupported collection catalog')
    for name, value in data['collections'].items():
        if not vpm.PACKAGE.fullmatch(name) or not isinstance(value.get('removable'), bool):
            raise ValueError('invalid collection metadata')
        vpm.checked_packages(value.get('packages'))
        if len(set(value['packages'])) != len(value['packages']):
            raise ValueError('duplicate collection package')
    for name, profile in data['profiles'].items():
        if not vpm.PACKAGE.fullmatch(name) or not profile.get('collections') or any(c not in data['collections'] for c in profile['collections']):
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


def read_state(path):
    try:
        state = json.loads(path.read_text())
    except FileNotFoundError:
        state = dict(schema_version=1, status='idle', collections={})
    if not isinstance(state, dict) or state.get('schema_version') != 1 or state.get('status') != 'idle' or not isinstance(state.get('collections'), dict):
        raise RuntimeError('collection state requires manual reconciliation; inspect '+str(path))
    # Preserve earlier records as individual selections. Never infer ownership from an installed package alone.
    state.setdefault('selections', {'collections/'+name: [name] for name in state['collections']})
    return state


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


def collection_change(data, kind, action, names, preview=False):
    expand(data, kind, names)  # Refuse unknown identifiers before entering the transaction lock.
    path = STATE/'collections.json'
    if preview:
        # Removal needs a local ownership journal. Read it without making directories or taking a write lock.
        state = read_state(path) if action == 'remove' else {'selections': {}}
        groups, packages, _ = change_plan(data, state, kind, action, names)
        return dict(action=action, collections=groups, requested_packages=packages,
            scope='preview only; installed state, dependencies and signatures are checked when applying',
            removal='only acquired packages with no remaining references; no cascade')
    with vpm.locked_source('arch') as journal:
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        state = read_state(path)
        groups, packages, selections = change_plan(data, state, kind, action, names)
        before = set(vpm.invoke(['pacman', '-Qq'], True, 60).splitlines())
        state.update(status='started', pending=dict(id=uuid.uuid4().hex, action=action,
            kind=kind, names=names, collections=groups, packages=packages, timestamp=datetime.now(timezone.utc).isoformat()))
        vpm.write_record(path, state)
        try:
            if packages:
                record = vpm.run_locked(journal, 'arch', 'install' if action == 'install' else 'remove-exact', packages)
                state['pending']['vpm_transaction'] = record['id']
            after = set(vpm.invoke(['pacman', '-Qq'], True, 60).splitlines())
            if action == 'install':
                if not set(packages) <= after:
                    raise RuntimeError('requested packages absent after install')
                # Each new package is owned once; references from other groups protect shared packages.
                acquired = {p for entry in state['collections'].values() for p in entry['acquired']}
                for name in groups:
                    members = data['collections'][name]['packages']
                    old = state['collections'].get(name, {}).get('acquired', [])
                    owned = sorted(set(old) | {p for p in members if p not in before and p not in acquired})
                    state['collections'][name] = dict(packages=members, acquired=owned)
                    acquired.update(owned)
            else:
                if set(packages) & after:
                    raise RuntimeError('requested removals remain installed')
                # Transfer shared package ownership when its original collection is removed.
                orphaned = {p for name in groups for p in state['collections'][name]['acquired']} - set(packages)
                for name in groups:
                    del state['collections'][name]
                for package in sorted(orphaned):
                    for entry in state['collections'].values():
                        if package in entry['packages']:
                            entry['acquired'] = sorted(set(entry['acquired']) | {package})
                            break
            state.update(status='idle', selections=selections, last_transaction=state.pop('pending'))
            vpm.write_record(path, state)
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
        command = sub.add_parser(name, help='list, inspect, install or remove a '+name)
        command.add_argument('action', choices=['list','info','install','remove'])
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
            else:
                print(json.dumps(collection_change(data, kind, args.action, args.names, args.plan), indent=2))
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f'VOID PKG: {error}\n')


if __name__ == '__main__':
    main()
