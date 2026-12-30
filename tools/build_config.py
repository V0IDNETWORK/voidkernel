"""Invalidate objects when compiler, linker or command-line flags change."""
from pathlib import Path
import json
import sys

destination = Path(sys.argv[1])
content = json.dumps(sys.argv[2:], indent=2) + "\n"
if not destination.exists() or destination.read_text() != content:
    destination.write_text(content)
