"""Remove one architecture's build output while preserving audit snapshots."""
from pathlib import Path
import shutil
import sys

root = (Path.cwd() / "build").resolve()
target = Path(sys.argv[1]).resolve()
if root not in target.parents:
    raise SystemExit("clean target must be inside build/, not build/ itself")
if target.exists():
    shutil.rmtree(target)
