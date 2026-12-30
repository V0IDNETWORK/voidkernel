"""Ask the installed Codex app server to discover skills; no model turn is run."""
import json
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

WANTED = {"dwarf-expert", "variant-analysis"}


def main() -> None:
    executable = shutil.which("codex")
    if not executable:
        raise SystemExit("Codex is not on this host's PATH")
    output = Path("build/test-results")
    output.mkdir(parents=True, exist_ok=True)
    lines: queue.Queue = queue.Queue()
    with (output / "codex-skill-loader.stderr.log").open("wb") as stderr:
        server = subprocess.Popen([executable, "app-server", "--stdio"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=stderr, text=True, encoding="utf-8")
        def read_lines() -> None:
            for line in server.stdout:
                lines.put(line)
        threading.Thread(target=read_lines, daemon=True).start()
        def send(message: dict) -> None:
            server.stdin.write(json.dumps(message) + "\n")
            server.stdin.flush()
        def response(request_id: int) -> dict:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                try:
                    message = json.loads(lines.get(timeout=1))
                except queue.Empty:
                    if server.poll() is not None:
                        raise RuntimeError("Codex app server exited")
                    continue
                if message.get("id") == request_id:
                    if "error" in message:
                        raise RuntimeError(message["error"])
                    return message["result"]
            raise TimeoutError("Timed out waiting for Codex discovery")
        try:
            send({"id": 1, "method": "initialize", "params": {
                "clientInfo": {"name": "voidkernel-skill-verification",
                               "version": "1.0"}}})
            response(1)
            send({"method": "initialized", "params": {}})
            send({"id": 2, "method": "skills/list",
                  "params": {"cwds": [str(Path.cwd())], "forceReload": True}})
            result = response(2)
            found = []
            for entry in result.get("data", []):
                found.extend(skill for skill in entry.get("skills", [])
                             if skill.get("name") in WANTED)
            names = {skill["name"] for skill in found if skill.get("enabled", True)}
            report = {"method": "skills/list", "cwd": str(Path.cwd()),
                      "passed": WANTED <= names, "skills": found}
            (output / "codex-skill-discovery.json").write_text(
                json.dumps(report, indent=2), encoding="utf-8")
            print(json.dumps(report, indent=2))
            if not report["passed"]:
                raise SystemExit("Installed skills were not discovered or enabled")
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    main()
