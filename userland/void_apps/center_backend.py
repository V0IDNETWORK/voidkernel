"""Native software inventory and narrowly scoped VPK transaction entry point."""
import argparse
import codecs
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SHARE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHARE))
import vpk
import vpm

HELPER = '/usr/share/void/void_apps/center_backend.py'
PROTECTED = {'pacman', 'python', 'sudo', 'systemd', 'linux-lts', 'gnome-shell',
             'gdm', 'networkmanager', 'plasma-workspace', 'sddm'}


def query(arguments, empty_ok=False):
    result = subprocess.run(['/usr/bin/pacman', *arguments], capture_output=True,
                            text=True, timeout=60, check=False,
                            env={**os.environ, 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'})
    if result.returncode and not (empty_ok and result.returncode == 1 and not result.stderr.strip()):
        raise RuntimeError(result.stderr.strip()[-2000:] or 'Pacman query failed')
    return result.stdout


def parse_catalog(available, installed):
    versions = {}
    for line in installed.splitlines():
        name, version = line.split()
        vpm.checked_packages([name])
        versions[name] = version
    entries = {}
    for line in available.splitlines():
        repository, name, version, *_ = line.split()
        vpm.checked_packages([repository, name])
        if name not in entries:
            entries[name] = dict(name=name, repository=repository, version=version,
                                 installed=versions.get(name))
    for name, version in versions.items():
        entries.setdefault(name, dict(name=name, repository=None, version=None, installed=version))
    return sorted(entries.values(), key=lambda entry: entry['name'])


def read_request(action, name=None):
    if action == 'catalog':
        data = vpk.catalog()
        return dict(packages=parse_catalog(query(['-Sl']), query(['-Q'])),
                    collections=data['collections'], limits=data['limits'])
    if action == 'repositories':
        return dict(policies=vpm.signature_guard(),
                    mirrors=Path('/etc/pacman.d/mirrorlist').read_text(),
                    notice='Policy, not artifact verification. Repository editing is CLI-only. No sources added.')
    if action == 'updates':
        return dict(output=query(['-Qu'], empty_ok=True),
                    notice='Cached databases only. Full upgrade refreshes all repositories; no partial upgrades.')
    if action == 'details':
        vpm.checked_packages([name])
        try:
            information = query(['-Si', name])
        except RuntimeError:
            information = query(['-Qi', name])
        return dict(output=information,
                    notice='Native packages are not sandboxed. Metadata is not a security certification. '
                           'Dependencies, licenses, packager and sizes follow; final resolution occurs at apply time.')
    if action == 'collection':
        data = vpk.catalog()
        groups, packages = vpk.expand(data, 'collections', [name])
        return dict(collections=groups, packages=packages,
                    notice='Definition only; not installed status. VPK checks ownership when removing.')
    raise ValueError('unsupported read action')


def validate_change(action, names):
    if action == 'upgrade':
        if names:
            raise ValueError('upgrade does not accept names')
    elif action in ('install', 'remove'):
        if len(names) != 1:
            raise ValueError('select exactly one package')
        vpm.checked_packages(names)
        if action == 'remove' and names[0] in PROTECTED:
            raise ValueError('core package removal is not offered by the Center')
    elif action in ('collection-install', 'collection-remove'):
        if len(names) != 1:
            raise ValueError('select exactly one collection')
        data = vpk.catalog()
        vpk.expand(data, 'collections', names)
        if action == 'collection-remove' and not data['collections'][names[0]]['removable']:
            raise ValueError('protected collection')
    else:
        raise ValueError('unsupported change')


def apply_change(action, names):
    validate_change(action, names)
    if Path(__file__).resolve() != Path(HELPER):
        raise RuntimeError('transactions require the installed root-owned helper')
    vpm.target_guard()
    if os.geteuid() != 0:
        raise RuntimeError('administrator authentication required')
    os.environ['LC_ALL'] = 'C'
    os.environ['PATH'] = '/usr/bin:/bin'
    if action.startswith('collection-'):
        result = vpk.collection_change(vpk.catalog(), 'collections', action.split('-')[1], names,
                                       executor=native_transaction)
        print(json.dumps(result, indent=2), flush=True)
    else:
        vpm.transaction('arch', 'remove-exact' if action == 'remove' else action, names,
                        executor=native_transaction)


def helper_command(action, names=()):
    validate_change(action, list(names))
    return ['/usr/bin/pkexec', '--disable-internal-agent', '/usr/bin/python3', '-I', '-B',
            HELPER, 'apply', action, *names]


def pending_confirmation(text):
    return text.rstrip().endswith(('Proceed with installation? [Y/n]',
                                  'Do you want to remove these packages? [Y/n]'))


def native_transaction(arguments, input_stream=None, output_stream=None, timeout=3600):
    import selectors
    import signal
    input_stream = input_stream or sys.stdin.buffer
    output_stream = output_stream or sys.stdout.buffer
    child = subprocess.Popen(arguments, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, start_new_session=True,
                             env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'HOME': '/root', 'TERM': 'dumb'})
    approved = False
    awaiting = False
    queued_approval = False
    tail = ''
    decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
    deadline = time.monotonic()+timeout
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ, 'output')
            selector.register(input_stream, selectors.EVENT_READ, 'answer')
            while selector.get_map():
                if time.monotonic() >= deadline:
                    raise vpm.TransactionUncertain('package backend timed out; inspect its journal before retrying')
                for key, _ in selector.select(0.2):
                    if key.data == 'output':
                        payload = os.read(child.stdout.fileno(), 65536)
                        if not payload:
                            selector.unregister(child.stdout)
                            if input_stream in selector.get_map():
                                selector.unregister(input_stream)
                            break
                        output_stream.write(payload)
                        output_stream.flush()
                        tail = (tail+decoder.decode(payload))[-8192:]
                        if pending_confirmation(tail) and not awaiting:
                            awaiting = True
                            if queued_approval:
                                child.stdin.write(bytes([121, 10]))
                                child.stdin.flush()
                                approved = True
                                queued_approval = False
                                awaiting = False
                                tail = ''
                            elif input_stream not in selector.get_map():
                                selector.register(input_stream, selectors.EVENT_READ, 'answer')
                    else:
                        response = os.read(input_stream.fileno(), 64)
                        selector.unregister(input_stream)
                        if response != b'y\n':
                            if approved:
                                raise vpm.TransactionUncertain('confirmation interrupted after an earlier approval')
                            raise vpm.TransactionCancelled('Cancelled before authorizing a package commit')
                        if not awaiting:
                            queued_approval = True
                            continue
                        child.stdin.write(response)
                        child.stdin.flush()
                        approved = True
                        awaiting = False
                        tail = ''
            code = child.wait(timeout=10)
            if code:
                error = f'Pacman exited {code}; inspect the transaction output'
                if approved:
                    raise vpm.TransactionUncertain(error)
                raise RuntimeError(error)
    except OSError as error:
        if approved:
            raise vpm.TransactionUncertain('communication failed after approval; inspect the journal') from error
        raise
    finally:
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=10)
        child.stdin.close()
        child.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['read', 'apply'])
    parser.add_argument('action')
    parser.add_argument('names', nargs='*')
    args = parser.parse_args()
    try:
        if args.mode == 'apply':
            apply_change(args.action, args.names)
        else:
            if len(args.names) > 1:
                raise ValueError('one query identifier permitted')
            print(json.dumps(read_request(args.action, args.names[0] if args.names else None)))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr, flush=True)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
