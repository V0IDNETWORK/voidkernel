#!/usr/bin/env python3
"""VPM: explicit package domains, validated argv, upstream signature enforcement and transaction evidence."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

INSTALL_RECEIPT = Path('/etc/void-install.json')
STRICT_DATABASES = Path('/etc/void/require-signed-databases')
BOOT_ARGUMENTS = Path('/proc/cmdline')

PACKAGE = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9@+_.:-]{0,127}$')
SOURCES = {
    'arch': dict(backend='pacman', domain='VOID OS Arch-derived native root', trust='Arch keyring; mandatory package signatures'),
    'ubuntu': dict(backend='APT/DPKG', domain='isolated rootless container void-ubuntu', trust='independent Ubuntu archive keyring'),
    'kali': dict(backend='APT/DPKG', domain='isolated rootless container void-kali', trust='independent Kali archive keyring')
}


class TransactionCancelled(RuntimeError):
    pass


class TransactionUncertain(RuntimeError):
    pass


def checked_packages(values):
    if not isinstance(values, (list, tuple)) or not values or any(not isinstance(v, str) or not PACKAGE.fullmatch(v) for v in values):
        raise ValueError('invalid package identifier')
    return values


def invoke(argv, capture=False, timeout=3600):
    completed = subprocess.run(argv, text=True, capture_output=capture, check=False, timeout=timeout)
    if completed.returncode:
        raise RuntimeError((completed.stderr or completed.stdout or f'command failed: {argv[0]}')[-2000:])
    return completed.stdout if capture else ''


def target_guard():
    if not Path('/etc/void-release').is_file():
        raise RuntimeError('package mutations require a VOID OS target root; host operations are refused')


def container_name(source):
    if source not in ('ubuntu', 'kali'):
        raise ValueError('unsupported compatibility package source')
    return 'void-' + source


def container_guard(source):
    if os.geteuid() == 0:
        raise RuntimeError('compatibility environments must run as a regular user with rootless Podman')
    info = json.loads(invoke(['podman','inspect',container_name(source)], True, 20))[0]
    if info.get('Config',{}).get('Labels',{}).get('io.void.package-domain') != source:
        raise RuntimeError('environment provenance label does not match package source')


def execute_plan(source, action, packages):
    if source not in SOURCES:
        raise ValueError('unsupported package source')
    if action not in ('install', 'remove', 'remove-exact', 'update', 'upgrade'):
        raise ValueError('unsupported package action')
    if action in ('update', 'upgrade') and packages:
        raise ValueError('update and upgrade do not accept package identifiers')
    if source == 'arch':
        if action == 'install':
            return ['pacman','-S','--needed',*checked_packages(packages)]
        if action == 'remove':
            return ['pacman','-Rns',*checked_packages(packages)]
        if action == 'remove-exact':
            return ['pacman','-R',*checked_packages(packages)]
        if action in ('update','upgrade'):
            return ['pacman','-Syu']  # Never perform an Arch partial upgrade.
    else:
        base = ['podman','exec','--user','0',container_name(source),'env','DEBIAN_FRONTEND=noninteractive']
        if action == 'install':
            return base + ['apt-get','install','--yes',*checked_packages(packages)]
        if action == 'remove':
            return base + ['apt-get','remove','--yes',*checked_packages(packages)]
        if action == 'update':
            return base + ['apt-get','-o','APT::Update::Error-Mode=any','update']
        if action == 'upgrade':
            return base + ['apt-get','dist-upgrade','--yes']
    raise ValueError('unsupported package action')


def signature_guard(config=Path('/etc/pacman.conf')):
    """Resolve includes and per-repository overrides with pacman's own parser."""
    base = ['pacman-conf', '--config', str(config)]
    repositories = invoke([*base, '--repo-list'], True, 20).splitlines()
    if not repositories or len(repositories) != len(set(repositories)) or not all(
            PACKAGE.fullmatch(repo) for repo in repositories):
        raise RuntimeError('missing or ambiguous package repositories')
    inherited = set(invoke([*base, 'SigLevel'], True, 20).split())
    strict = STRICT_DATABASES.exists() or STRICT_DATABASES.is_symlink()
    policies = {}
    for repository in repositories:
        tokens = set(invoke([*base, '--repo', repository, 'SigLevel'], True, 20).split()) or inherited
        # An absent repository override is reported as empty and inherits the global policy.
        # Nonempty output is expanded into effective package/database tokens by pacman-conf.
        # Checking the effective Package tokens also handles policies inside Include files.
        if not {'PackageRequired', 'PackageTrustedOnly'} <= tokens or tokens & {
                'PackageNever', 'PackageOptional', 'PackageTrustAll'}:
            raise RuntimeError('unsafe package signature policy for repository '+repository)
        # Only the two upstream development feeds may use optional database signatures.
        # The policy marker is presence-only; unreadable or broken links must not opt out.
        database = tokens & {'DatabaseOptional', 'DatabaseRequired'}
        if ('DatabaseTrustedOnly' not in tokens or tokens & {'DatabaseNever', 'DatabaseTrustAll'}
                or len(database) != 1 or ('DatabaseOptional' in database and
                (strict or repository not in {'core', 'extra'}))):
            raise RuntimeError('unsafe database signature policy for repository '+repository)
        policies[repository] = sorted(tokens)
    return policies


def state_directory():
    return Path('/var/lib/void-vpm') if os.geteuid() == 0 else Path.home()/'.local/state/void/vpm'


def write_record(path, record):
    """Publish whole journal records so interruption cannot silently truncate history."""
    temporary = path.with_name('.'+path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(json.dumps(record, indent=2)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if temporary.exists():
            temporary.unlink()


def unresolved_transactions(directory, source):
    pending = []
    for path in sorted(directory.glob('*.json')):
        try:
            record = json.loads(path.read_text())
            if not isinstance(record, dict) or record.get('source') not in SOURCES or record.get('state') not in {
                    'started', 'interrupted', 'committed', 'failed', 'reconciled', 'cancelled'}:
                raise ValueError('invalid transaction journal')
        except (OSError, ValueError):
            # An unreadable/old truncated journal cannot establish a clean prior outcome.
            pending.append(path.name)
            continue
        if record.get('source') == source and (record['state'] in ('started', 'interrupted') or
                (record['state'] == 'failed' and record.get('recovery_required'))):
            pending.append(str(record.get('id', path.name)))
    return pending


@contextmanager
def locked_source(source):
    """Serialize the whole read/modify/verify interval, including collection state."""
    target_guard()
    import fcntl  # Only required for mutations on the Linux target.
    if source == 'arch':
        if os.geteuid() != 0:
            raise RuntimeError('native package changes require sudo vpm (or an authorized graphical helper)')
    else:
        container_guard(source)
    state = state_directory()
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_fd = os.open(state/'transaction.lock', os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, 'w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError('another package transaction is in progress') from error
        pending = unresolved_transactions(state, source)
        if pending:
            raise RuntimeError('package outcome requires reconciliation before retry: '+', '.join(pending)+
                '; inspect the package database/processes and transaction history; VPM will not retry automatically')
        if source == 'arch':
            signature_guard()
        yield state


def update_snapshot(name):
    from void_recovery import create
    receipt = create(name)
    if receipt.get('state') != 'created_readonly' or receipt.get('snapshot') != name:
        raise RuntimeError('no verified read-only snapshot receipt')
    return receipt


def run_locked(state, source, action, packages, executor=None):
    """Run inside locked_source after checking the target and signature policy."""
    plan = execute_plan(source, action, packages)
    identity = uuid.uuid4().hex
    record = dict(id=identity, timestamp=datetime.now(timezone.utc).isoformat(), source=source,
                  action=action, packages=packages, state='started', rollback='not_created')
    path = state / (identity+'.json')
    full_update = source == 'arch' and action in ('update', 'upgrade')
    if full_update and not INSTALL_RECEIPT.is_file():
        if INSTALL_RECEIPT.is_symlink() or 'archisobasedir=void' not in BOOT_ARGUMENTS.read_text().split():
            raise RuntimeError('missing installation receipt outside live media; refusing unsnapshotted update')
    elif full_update:
        # The restored root must not inherit a pending journal entry for this update.
        try:
            record['rollback'] = update_snapshot('pre-update-'+identity)
        except Exception as error:
            record.update(state='failed', rollback='snapshot_failed', error=str(error))
            write_record(path, record)
            raise RuntimeError('pre-update snapshot failed; no packages changed: '+str(error)) from error
        print('Recovery snapshot: '+record['rollback']['snapshot'], file=sys.stderr, flush=True)
    write_record(path, record)
    try:
        (executor or invoke)(plan)
        record['state'] = 'committed'
    except TransactionCancelled as error:
        record.update(state='cancelled', outcome='package_commit_not_authorized', error=str(error))
        raise
    except (subprocess.TimeoutExpired, KeyboardInterrupt, TransactionUncertain) as error:
        # Killing a Podman exec client does not prove that its package process stopped.
        record.update(state='interrupted', outcome='unknown', recovery_required=True,
            error=str(error), recovery='Inspect package processes, locks and database health before manually resolving this record')
        raise RuntimeError('package operation interrupted; outcome unknown; no automatic retry') from error
    except (OSError, RuntimeError) as error:
        record['state'] = 'failed'
        record['error'] = str(error)
        if full_update and isinstance(record['rollback'], dict):
            # A nonzero Pacman exit cannot establish that no databases or files changed.
            record.update(outcome='unknown', recovery_required=True)
            raise RuntimeError(f"{error}; further package changes blocked. Inspect history or restore "
                               + record['rollback']['snapshot'] + ' from live media') from error
        raise
    finally:
        write_record(path, record)
    return record


def transaction(source, action, packages, executor=None):
    # Reject malformed requests before any authentication, subprocess or journal access.
    execute_plan(source, action, packages)
    with locked_source(source) as state:
        arguments = {} if executor is None else dict(executor=executor)
        print(json.dumps(run_locked(state, source, action, packages, **arguments), indent=2))


def environment(action, source=None):
    if action=='list':
        print(invoke(['podman','ps','-a','--filter','label=io.void.package-domain','--format','json'],True,20));return
    if source not in ('ubuntu','kali'):
        raise ValueError('environment source must be ubuntu or kali')
    target_guard()
    if os.geteuid()==0:
        raise RuntimeError('use a regular user; rootless Podman is required')
    if action=='create':
        image={'ubuntu':'docker.io/library/ubuntu:26.04','kali':'docker.io/kalilinux/kali-rolling:latest'}[source]
        invoke(['podman','pull',image])
        image_info=json.loads(invoke(['podman','image','inspect',image],True,20))[0]
        digest=image_info.get('Digest')
        if not digest or not digest.startswith('sha256:'):
            raise RuntimeError('OCI content digest is required before creating an environment')
        # OCI TLS/content verification is not a claim of publisher image signing.
        repository=image.split(':',1)[0]+'@'+digest
        invoke(['podman','run','--detach','--name',container_name(source),'--label','io.void.package-domain='+source,
            '--security-opt','no-new-privileges','--pids-limit','512','--memory','1g',repository,'sleep','infinity'])
        print('Environment created at immutable OCI digest '+digest)
    elif action=='start':
        container_guard(source);invoke(['podman','start',container_name(source)])
    else:
        raise ValueError('unknown environment action')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['search','install','remove','update','upgrade','list','info',
        'list-sources','doctor','env','run','history','mirror'])
    parser.add_argument('values',nargs='*')
    parser.add_argument('--source',choices=SOURCES,default='arch')
    args=parser.parse_intermixed_args()
    source=args.source;values=args.values
    try:
        if args.action=='list-sources':
            print(json.dumps(SOURCES,indent=2))
        elif args.action in ('install','remove','update','upgrade'):
            transaction(source,args.action,values)
        elif args.action=='env':
            environment(values[0] if values else 'list',values[1] if len(values)>1 else None)
        elif args.action=='run':
            if not values:raise ValueError('program required')
            target_guard()
            if source=='arch':invoke(values)
            else:container_guard(source);invoke(['podman','exec',container_name(source),*values])
        elif args.action in ('search','list','info'):
            if source=='arch':
                option={'search':'-Ss','list':'-Q','info':'-Si'}[args.action]
                if args.action=='info':checked_packages(values)
                if any(v.startswith('-') or len(v)>100 for v in values):raise ValueError('invalid query')
                invoke(['pacman',option,*values],timeout=60)
            else:
                container_guard(source)
                option={'search':'search','list':'list','info':'show'}[args.action]
                if any(v.startswith('-') or len(v)>100 for v in values):raise ValueError('invalid query')
                invoke(['podman','exec',container_name(source),'apt',option,*values],timeout=60)
        elif args.action=='doctor':
            checks=dict(target_root=Path('/etc/void-release').exists(),architecture=os.uname().machine,
                pacman=bool(shutil.which('pacman')),podman=bool(shutil.which('podman')),
                curated_void_repositories='not deployed',secure_boot='not verified',
                rollback='native updates require a system snapshot; offline restore' if INSTALL_RECEIPT.is_file() else 'no install receipt')
            try:
                policies = signature_guard()
                checks['package_signatures']='required'
                checks['database_signatures']={repo: 'required' if 'DatabaseRequired' in tokens else 'optional'
                                                for repo,tokens in policies.items()}
            except (OSError,RuntimeError) as error:
                checks['package_signatures']='policy rejected: '+str(error)
            if os.geteuid() == 0:
                checks['native_recovery_required'] = unresolved_transactions(state_directory(), 'arch')
            print(json.dumps(checks,indent=2))
        elif args.action=='history':
            root=state_directory()
            for path in sorted(root.glob('*.json'))[-50:]:print(path.read_text())
        elif args.action=='mirror':
            if source=='arch':print(Path('/etc/pacman.d/mirrorlist').read_text())
            else:
                container_guard(source)
                invoke(['podman','exec',container_name(source),'find','/etc/apt/sources.list.d','-type','f','-maxdepth','1','-exec','cat','{}',';'])
    except (ValueError,RuntimeError,OSError,subprocess.TimeoutExpired) as error:
        parser.exit(2,f'VPM: {error}\n')


if __name__=='__main__':main()
