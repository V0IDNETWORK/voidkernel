#!/usr/bin/env python3
"""Sign or verify a complete VOID downloads directory offline (Linux, Python 3.11+).

Pass --public-key outside the bundle and obtain --fingerprint independently.
Signing uses the configured GnuPG agent and GNUPGHOME. Verification never
reads the signer's keyring. The detached signature covers SHA256SUMS.txt.
"""
import argparse
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory


MANIFEST = 'SHA256SUMS.txt'
SIGNATURE = MANIFEST + '.asc'
FILES = {'voidkernel.zip', 'checks.json', 'inventory.json', 'sbom.cdx.json', 'INSTALL.md'}
ISO = re.compile(r'void-os-linux-x86_64-[0-9]{8}\.iso')


class ReleaseError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise ReleaseError(message)


@contextmanager
def directory(path):
    # Walk from the root. O_NOFOLLOW on just the final name misses linked parents.
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parts = path.absolute().parts
    fd = os.open(parts[0], flags)
    try:
        for part in parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def regular(folder, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_size, 'Expected a nonempty regular file')
        yield stream


def read(folder, name, limit):
    with regular(folder, name) as stream:
        data = stream.read(limit + 1)
        require(len(data) <= limit, 'Oversized key, signature or checksum manifest')
        return data


def check_bundle(folder, manifest, signed):
    # Validate the entire list before opening any name supplied by the manifest.
    hashes = {}
    for row in manifest.split(b'\n')[:-1]:
        match = re.fullmatch(rb'([0-9a-f]{64})  ([a-zA-Z0-9_.-]+)', row)
        require(match, 'Invalid SHA256SUMS.txt entry')
        name = match[2].decode('ascii')
        require(name not in hashes, 'Duplicate checksum entry')
        hashes[name] = match[1].decode('ascii')
    images = {name for name in hashes if ISO.fullmatch(name)}
    require(manifest.endswith(b'\n') and len(images) == 1 and hashes.keys() == FILES | images,
            'Expected one ISO and exactly the required VOID files in SHA256SUMS.txt')
    extras = {MANIFEST, SIGNATURE} if signed else {MANIFEST}
    require(set(os.listdir(folder)) == hashes.keys() | extras,
            'Missing or extra bundle files, or signature already present')
    for name, expected in hashes.items():
        with regular(folder, name) as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == expected,
                    'Checksum mismatch for ' + name)


def run(*args, data, home=None):
    env = None if home is None else dict(os.environ, GNUPGHOME=home)
    result = subprocess.run(args, input=data, capture_output=True, env=env, timeout=120)
    require(result.returncode == 0, args[0] + ' failed during key or signature processing')
    return result.stdout


def keyring(home, public, pin):
    # Inspect without importing secret material. Keep only the supplied public
    # certificate in an isolated, binary keyring for gpgv.
    gpg = ('gpg', '--no-options', '--batch', '--no-autostart', '--no-auto-key-retrieve')
    listing = run(*gpg, '--with-colons', '--show-keys', data=public, home=home)
    rows = [row.split(b':') for row in listing.splitlines()]
    require(sum(row[0] == b'pub' for row in rows) == 1 and
            not any(row[0] in (b'sec', b'ssb') for row in rows),
            'Supply exactly one OpenPGP public certificate')
    valid = set()
    primary = None
    current = None
    for row in rows:
        if row[0] in (b'pub', b'sub'):
            current = row
        elif row[0] == b'fpr' and current is not None:
            fingerprint = row[9].decode('ascii')
            if current[0] == b'pub':
                primary = fingerprint
            if current[1] not in (b'r', b'e', b'd', b'i'):
                valid.add(fingerprint)
            current = None
    require(primary == pin and pin in valid, 'Public key is invalid or does not match the pinned primary')
    path = Path(home) / 'release.gpg'
    path.write_bytes(run(*gpg, '--dearmor', data=public, home=home))
    return path, valid


def verify(home, ring, valid, pin, manifest, signature):
    path = Path(home) / SIGNATURE
    path.write_bytes(signature)
    status = run('gpgv', '--status-fd', '1', '--keyring', ring, path, '-',
                 data=manifest, home=home)
    records = [line.split()[1:] for line in status.splitlines() if line.startswith(b'[GNUPG:] ')]
    signatures = [row for row in records if row[0] == b'VALIDSIG']
    require(len(signatures) == 1 and sum(row[0] == b'GOODSIG' for row in records) == 1,
            'Expected exactly one valid, current signature')
    # VALIDSIG reports signing subkey, digest algorithm, signature class and primary.
    row = signatures[0]
    require(len(row) == 11 and row[1].decode('ascii') in valid and
            row[8] in (b'8', b'9', b'10') and row[9] == b'00' and row[10] == pin.encode('ascii'),
            'Expected a binary signature with SHA-256 or stronger by the pinned primary or subkey')


def process(args):
    pin = args.fingerprint.upper()
    require(re.fullmatch(r'(?:[A-F0-9]{40}|[A-F0-9]{64})', pin), 'Pass a full primary fingerprint')
    with directory(args.public_key.parent) as folder:
        public = read(folder, args.public_key.name, 4 * 1024 * 1024)
    with TemporaryDirectory() as home, directory(args.bundle) as folder:
        ring, valid = keyring(home, public, pin)
        manifest = read(folder, MANIFEST, 4096)
        if args.action == 'verify':
            verify(home, ring, valid, pin, manifest, read(folder, SIGNATURE, 65536))
            check_bundle(folder, manifest, signed=True)
            return
        check_bundle(folder, manifest, signed=False)
        signature = run('gpg', '--no-options', '--batch', '--local-user', pin, '--digest-algo',
                        'SHA256', '--armor', '--detach-sign', '--output', '-', data=manifest)
        verify(home, ring, valid, pin, manifest, signature)
        require(manifest == read(folder, MANIFEST, 4096), 'Checksum manifest changed while signing')
        fd = os.open(SIGNATURE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=folder)
        with os.fdopen(fd, 'wb') as output:
            output.write(signature)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('sign', 'verify'))
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--public-key', type=Path, required=True)
    parser.add_argument('--fingerprint', required=True)
    args = parser.parse_args()
    if not sys.platform.startswith('linux'):
        parser.error('Use Linux or WSL with gpg and gpgv')
    try:
        process(args)
    except ReleaseError as exc:
        raise SystemExit('FAIL ' + str(exc)) from None
    except (OSError, ValueError, IndexError, subprocess.SubprocessError) as exc:
        raise SystemExit('FAIL release signing or verification (' + type(exc).__name__ + ')') from None
    print('PASS', args.action, SIGNATURE, 'primary', args.fingerprint.upper())


if __name__ == '__main__':
    main()
