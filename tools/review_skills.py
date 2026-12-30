"""Download pinned skill instructions for review without executing their code."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import tempfile
import urllib.request

REPOSITORY = "trailofbits/skills"
REVISION = "c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5"
CANDIDATES = (
    "plugins/dwarf-expert/skills/dwarf-expert",
    "plugins/c-review/skills/c-review",
    "plugins/audit-context-building/skills/audit-context-building",
    "plugins/variant-analysis/skills/variant-analysis",
    "plugins/testing-handbook-skills/skills/address-sanitizer",
    "plugins/testing-handbook-skills/skills/libfuzzer",
    "plugins/testing-handbook-skills/skills/harness-writing",
    "plugins/testing-handbook-skills/skills/coverage-analysis",
)


def main() -> None:
    cached = Path(tempfile.gettempdir()) / "voidkernel-research"
    snapshot = cached / "trailofbits-tree.json"
    if snapshot.exists():
        tree = json.loads(snapshot.read_text())
    else:
        url = f"https://api.github.com/repos/{REPOSITORY}/git/trees/{REVISION}?recursive=1"
        with urllib.request.urlopen(url, timeout=45) as response:
            tree = json.load(response)
    if tree.get("sha") != REVISION:
        raise ValueError("unexpected skill source revision")
    revision = tree["sha"]
    output = Path("build/skill-review")
    output.mkdir(parents=True, exist_ok=True)
    paths = [item["path"] for item in tree["tree"]
             if item["type"] == "blob" and any(
                 item["path"].startswith(prefix + "/")
                 for prefix in CANDIDATES)]

    def fetch(source: str) -> dict:
        relative = PurePosixPath(source)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("unsafe repository path")
        url = f"https://raw.githubusercontent.com/{REPOSITORY}/{revision}/{source}"
        with urllib.request.urlopen(url, timeout=45) as response:
            content = response.read(2 * 1024 * 1024 + 1)
        if len(content) > 2 * 1024 * 1024:
            raise ValueError("review file exceeds limit")
        destination = output.joinpath(*relative.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return {"path": source, "bytes": len(content),
                "sha256": sha256(content).hexdigest(), "url": url}

    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(fetch, paths))
    report = {"repository": REPOSITORY, "revision": revision,
              "candidates": CANDIDATES, "files": files,
              "execution": "No downloaded scripts executed"}
    (output / "manifest.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({"revision": revision, "files": len(files),
                      "bytes": sum(item["bytes"] for item in files)}))


if __name__ == "__main__":
    main()
