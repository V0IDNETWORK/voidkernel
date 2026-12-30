"""Check local Markdown links and required implementation-spec sections."""
from pathlib import Path
import re

root = Path.cwd()
failures = []
files = [*root.glob("VOIDKERNEL_*.md"), *root.joinpath("docs").rglob("*.md")]
for document in files:
    for target in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
        if "://" in target or target.startswith("#"):
            continue
        if not (document.parent / target.split("#")[0]).exists():
            failures.append(f"{document.relative_to(root)}: missing link {target}")
sections = ("Current state", "Required research", "Architectural decisions",
            "Exact files and components affected", "Implementation tasks",
            "Dependencies", "Security implications", "Testing requirements",
            "Acceptance criteria", "Potential failure scenarios", "Rollback strategy")
specifications = [*root.joinpath("docs/roadmap/specs").glob("*.md"),
                  *root.joinpath("docs/roadmap").glob("voidkernel_v*.md")]
for document in specifications:
    if document.name == "README.md":
        continue
    text = document.read_text()
    for section in sections:
        if f"## {section}" not in text:
            failures.append(f"{document.relative_to(root)}: missing {section}")
if failures:
    raise SystemExit("\n".join(failures))
print(f"PASS: {len(files)} documentation files and {len(specifications) - 1} specifications")
