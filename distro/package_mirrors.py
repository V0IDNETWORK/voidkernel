"""Stage ordered HTTPS package mirrors without changing Pacman's signature policy."""
from pathlib import Path


MIRRORS = (
    'https://mirror.pkgbuild.com/$repo/os/$arch',
    'https://geo.mirror.pkgbuild.com/$repo/os/$arch',
)


def configure(root):
    root = Path(root).resolve(strict=True)
    mirrorlist = root / 'etc/pacman.d/mirrorlist'
    if mirrorlist.is_symlink() or not mirrorlist.resolve().is_relative_to(root):
        raise ValueError('package mirror destination must stay inside the target root')
    mirrorlist.parent.mkdir(parents=True, exist_ok=True)
    mirrorlist.write_text(
        '# VOID OS: ordered HTTPS mirrors; Pacman signature policy is unchanged.\n' +
        ''.join('Server = ' + mirror + '\n' for mirror in MIRRORS),
        encoding='utf-8')
    mirrorlist.chmod(0o644)
