"""Inventory project files and validate local text formats without running application code."""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit


PORTAL_DOCUMENTATION_SOURCES = {
    "portal/public/docs/start.md": "README.md",
    "portal/public/docs/install.md": "INSTALL.md",
    "portal/public/docs/kernel.md": "BUILD.md",
    "portal/public/docs/architecture.md": "docs/architecture/VOID_SYSTEM_ARCHITECTURE.md",
    "portal/public/docs/releases.md": "reports/VOID_OS_RELEASE_CERTIFICATION.md",
    "portal/public/docs/contribute.md": "CONTRIBUTING.md",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="build/local/file-review.json")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = Path(args.output).resolve()
    if root / "build" not in output.parents:
        parser.error("output must be below build/")
    entries, failures = [], []
    for base, directories, names in os.walk(root):
        directories[:] = sorted(name for name in directories
            if name not in {".git", "__pycache__", "node_modules", "dist", ".vercel"} and not (Path(base) == root and name in {"build", "youtube", "output", ".playwright-cli"}))
        for name in sorted(names):
            if name.lower().startswith("codex-session-") and name.lower().endswith(".md"):
                continue
            if name.lower().startswith('.env') or Path(name).suffix.lower() in {'.key','.p12','.pem','.pfx'}:
                continue
            path = Path(base) / name
            content = path.read_bytes()
            relative = path.relative_to(root).as_posix()
            entry = {"path": relative, "bytes": len(content),
                     "sha256": hashlib.sha256(content).hexdigest(), "checks": ["read-and-hash"]}
            entries.append(entry)
            if path.suffix.lower() in {".png", ".jpg", ".gif", ".ico", ".pdf"}:
                continue
            try:
                text = content.decode("utf-8")
                entry["lines"] = len(text.splitlines())
                entry["checks"].append("utf8")
                if path.suffix == ".py":
                    ast.parse(text, filename=relative)
                    entry["checks"].append("python-ast")
                elif path.suffix == ".json":
                    json.loads(text)
                    entry["checks"].append("json")
                elif path.suffix == ".sh":
                    result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
                    if result.returncode:
                        failures.append({"path": relative, "issue": result.stderr.strip()})
                    entry["checks"].append("bash-syntax")
                elif path.suffix == ".md":
                    canonical = PORTAL_DOCUMENTATION_SOURCES.get(relative)
                    if canonical:
                        entry["canonical_documentation_source"] = canonical
                        entry["link_check_scope"] = ("Copied portal snapshot: relative links are checked at the canonical source; "
                                                     "portal/scripts/check.mjs verifies exact snapshot bytes")
                        entry["checks"].append("local-markdown-links-via-canonical-source")
                        if not (root / canonical).is_file():
                            failures.append({"path": relative, "issue": "missing canonical documentation source"})
                    else:
                        for target in re.findall(r"\]\(([^)]+)\)", text):
                            target = target.strip().strip("<>")
                            if urlsplit(target).scheme or target.startswith("#"):
                                continue
                            target_path = unquote(target.split("#")[0])
                            if target_path and not (path.parent / target_path).exists():
                                failures.append({"path": relative, "issue": f"missing link: {target}"})
                        entry["checks"].append("local-markdown-links")
                for expression in (r"gh[pousr]_[A-Za-z0-9_]{30,}",
                                   r"github_pat_[A-Za-z0-9_]{30,}",
                                   r"-----BEGIN [A-Z ]*PRIVATE KEY-----"):
                    for match in re.finditer(expression, text):
                        line = text.count("\n", 0, match.start()) + 1
                        failures.append({"path": relative, "line": line,
                                         "issue": "potential credential material; value suppressed"})
            except (UnicodeError, SyntaxError, ValueError) as error:
                failures.append({"path": relative, "issue": str(error)})
    report = {"recorded_utc": datetime.now(timezone.utc).isoformat(),
              "scope": "Project files excluding build, local media, browser output, .git, session exports, private environment/key files, bytecode and generated node_modules/dist/.vercel directories",
              "limitations": "Format/link checks and inventory do not prove runtime correctness; see build and QEMU evidence",
              "files": entries, "counts": dict(Counter(Path(item["path"]).suffix or "[no extension]" for item in entries)),
              "passed": not failures, "failures": failures}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{'PASS' if not failures else 'FAIL'}: {len(entries)} project files; {len(failures)} format/link/credential findings")
    for failure in failures:
        print(f"{failure['path']}: {failure['issue']}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
