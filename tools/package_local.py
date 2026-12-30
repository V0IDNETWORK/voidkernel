"""Package only locally validated images, with checksums and boot evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tarfile
import zipfile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-root", default="build/local")
    parser.add_argument("--label", default=datetime.now(timezone.utc).strftime("%Y%m%d"))
    args = parser.parse_args()
    if not args.label or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-" for c in args.label):
        parser.error("label must contain only letters, digits, dots or hyphens")
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    directory = Path(args.build_root).resolve()
    if root / "build" not in directory.parents:
        parser.error("build-root must be below build/")
    report = json.loads((directory / "manifest.json").read_text())
    if not report.get("passed") or not report.get("validated"):
        parser.error("a passing validated manifest is required before packaging")
    source_audit = json.loads((directory / "file-review.json").read_text())
    if not source_audit.get("passed"):
        parser.error("the project-file review must pass before packaging")
    for artifact in report["artifacts"]:
        path = root / artifact["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != artifact["sha256"]:
            parser.error(f"artifact differs from tested manifest: {artifact['path']}")
    output = directory / "release"
    output.mkdir(exist_ok=True)
    produced = []
    for arch in report["architectures"]:
        destination = output / f"voidkernel-{arch}-bootstrap-{args.label}.tar.gz"
        with tarfile.open(destination, "w:gz") as archive:
            for artifact in report["artifacts"]:
                if artifact["architecture"] == arch:
                    archive.add(root / artifact["path"], arcname=f"{arch}/{Path(artifact['path']).name}")
            archive.add(directory / "manifest.json", arcname="manifest.json")
            for evidence in sorted((directory / "test-results").glob(f"{arch}-*")):
                archive.add(evidence, arcname=f"test-results/{evidence.name}")
            archive.add(root / "docs/testing/LOCAL_BUILD.md", arcname="LOCAL_BUILD.md")
        produced.append(destination)
    portable = output / f"voidkernel-local-bootstrap-{args.label}.zip"
    with zipfile.ZipFile(portable, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for entry in source_audit["files"]:
            path = root / entry["path"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                parser.error(f"file changed after review: {entry['path']}; run tools/audit_tree.py again")
            archive.write(path, entry["path"])
        for artifact in report["artifacts"]:
            archive.write(root / artifact["path"], artifact["path"])
        for path in [directory / "manifest.json", directory / "file-review.json",
                     *sorted((directory / "logs").glob("*.log")),
                     *sorted((directory / "test-results").glob("*"))]:
            if path.is_file():
                archive.write(path, path.relative_to(root).as_posix())
    produced.append(portable)
    checksums = []
    for path in produced:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        checksums.append(f"{digest}  {path.name}")
        print(f"PACKAGED {path.name} ({path.stat().st_size} bytes)")
    (output / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n")
    print(f"Checksums: {(output / 'SHA256SUMS.txt').relative_to(root)}")


if __name__ == "__main__":
    main()
