"""Run required engineering checks and retain bounded, honest evidence."""
from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess

COMMANDS = [
    ("dependencies", ["make", "check"]),
    ("llvm-build", ["make", "-j2", "all", "prototypes"]),
    ("host-tests", ["make", "test-host"]),
    ("bios-128", ["make", "test-boot"]),
    ("uefi-128", ["make", "test-uefi"]),
    ("arm64", ["make", "test-arm64"]),
    ("riscv64", ["make", "test-riscv64"]),
    ("documentation", ["python3", "tools/check_docs.py"]),
    ("bios-2g", ["python3", "tests/boot_test.py", "--memory", "2G"]),
    ("uefi-2g", ["python3", "tests/boot_test.py", "--memory", "2G",
                   "--firmware", "uefi"]),
    ("gcc-build", ["make", "TOOLCHAIN=gcc", "BUILD_DIR=build/gcc",
                    "-j2", "all", "prototypes"]),
    ("static-analysis", ["make", "static-analysis"]),
    ("fuzz-parser", ["make", "fuzz"]),
    ("shellcheck", ["shellcheck", "scripts/check_deps.sh"]),
    ("dwarf-x86", ["llvm-dwarfdump", "--verify", "build/x86_64/voidkernel.elf"]),
    ("dwarf-arm", ["llvm-dwarfdump", "--verify", "build/aarch64/voidkernel.elf"]),
    ("python-syntax", ["python3", "-m", "compileall", "-q", "tests", "tools"]),
    ("negative-harness", ["make", "test-harness"]),
    ("toolchain-smoke", ["python3", "tools/toolchain_smoke.py"]),
    ("host-coverage", ["python3", "tools/host_coverage.py"]),
]


def main() -> None:
    output = Path("build/test-results")
    output.mkdir(parents=True, exist_ok=True)
    report = {"recorded_utc": datetime.now(timezone.utc).isoformat(), "checks": []}
    for name, command in COMMANDS:
        log = output / f"validation-{name}.log"
        print(f"RUN {name}", flush=True)
        with log.open("wb") as stream:
            try:
                result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                                        timeout=120, check=False)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
        report["checks"].append({"name": name, "command": command,
                                 "exit_code": code, "passed": code == 0,
                                 "log": str(log)})
        print(f"{'PASS' if code == 0 else 'FAIL'} {name}", flush=True)
        (output / "validation-summary.json").write_text(json.dumps(report, indent=2))
    if not all(item["passed"] for item in report["checks"]):
        raise SystemExit("Validation failures: inspect build/test-results/validation-*.log")


if __name__ == "__main__":
    main()
