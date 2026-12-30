"""Build local boot images and record checks against those exact artifacts."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

ARCHITECTURES = ("x86_64", "aarch64", "riscv64")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=("all", *ARCHITECTURES), default="all")
    parser.add_argument("--output", default="build/local")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    output = Path(args.output).resolve()
    if root / "build" not in output.parents or args.jobs < 1:
        parser.error("output must be below build/ and jobs must be positive")
    arches = ARCHITECTURES if args.arch == "all" else (args.arch,)
    logs = output / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    evidence = output / "test-results"
    evidence.mkdir(exist_ok=True)
    report = {"recorded_utc": datetime.now(timezone.utc).isoformat(),
              "host": platform.platform(), "architectures": list(arches),
              "scope": "Native research kernel: x64 GUI/RAMFS/limited PE; ARM64 and RISC-V flat-address virt ports; no physical hardware claim",
              "validated": args.validate, "passed": False, "checks": [], "artifacts": []}

    def save() -> None:
        (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def run(name: str, command: list[str], timeout: int = 180) -> None:
        log = logs / f"{name}.log"
        print(f"RUN {name}", flush=True)
        start = time.monotonic()
        with log.open("wb") as stream:
            try:
                result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                                        check=False, timeout=timeout)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
            except OSError as error:
                stream.write(str(error).encode())
                code = 127
        report["checks"].append({"name": name, "command": command, "exit_code": code,
                                 "passed": code == 0, "seconds": round(time.monotonic() - start, 3),
                                 "log": log.relative_to(root).as_posix()})
        save()
        if code:
            print(log.read_text(errors="replace")[-4000:], file=sys.stderr)
            raise SystemExit(f"FAIL {name}: see {log.relative_to(root)}")
        print(f"PASS {name}", flush=True)

    for arch in arches:
        directory = (output / arch).relative_to(root).as_posix()
        command = ["make", f"-j{args.jobs}", f"ARCH={arch}", "TOOLCHAIN=llvm",
                   f"BUILD_DIR={directory}", "all"]
        if arch == "x86_64":
            command += ["prototypes", "iso"]
        run(f"build-{arch}", command)
        run(f"dwarf-{arch}", ["llvm-dwarfdump", "--verify", f"{directory}/voidkernel.elf"])
        if args.validate:
            base = [sys.executable, "tests/boot_test.py", "--arch", arch,
                    "--output", evidence.relative_to(root).as_posix()]
            if arch == "x86_64":
                base += ["--iso", f"{directory}/voidkernel.iso"]
                for firmware, memory in (("bios", "128M"), ("uefi", "128M"),
                                         ("bios", "2G"), ("uefi", "2G")):
                    run(f"boot-{arch}-{firmware}-{memory}",
                        [*base, "--firmware", firmware, "--memory", memory], 45)
            else:
                suffix = "bin" if arch == "aarch64" else "elf"
                run(f"boot-{arch}", [*base, "--kernel", f"{directory}/voidkernel.{suffix}"], 45)
    if args.validate:
        run("void-core", [sys.executable, "tests/test_voidcore.py"])
        run("vpm-policy", [sys.executable, "tests/test_vpm.py"])
        run("vpk-collections", [sys.executable, "tests/test_vpk.py"])
        run("installer-safety", [sys.executable, "tests/test_installer.py"])
        if "x86_64" in arches:
            for firmware in ("bios", "uefi"):
                run(f"gui-{firmware}", [sys.executable, "tests/gui_test.py", "--iso",
                    str((output / "x86_64/voidkernel.iso").relative_to(root)), "--firmware", firmware,
                    "--output", str((output / "gui-test").relative_to(root))], 120)
        run("host-sanitizers", [sys.executable, "tests/run_host_tests.py"])
        run("static-analysis", ["make", "static-analysis"])
        run("parser-fuzz", ["make", "fuzz"])
        run("negative-boot-harness", [sys.executable, "tests/negative_boot_test.py"])
        run("documentation", [sys.executable, "tools/check_docs.py"])
        run("file-review", [sys.executable, "tools/audit_tree.py", "--output",
                            (output / "file-review.json").relative_to(root).as_posix()])
        run("shellcheck", ["shellcheck", "scripts/check_deps.sh"])
        if "x86_64" in arches:
            directory = (output / "gcc-x86_64").relative_to(root).as_posix()
            run("independent-gcc", ["make", "-j2", "ARCH=x86_64", "TOOLCHAIN=gcc",
                                     f"BUILD_DIR={directory}", "all", "prototypes"])
    for arch in arches:
        for artifact in sorted((output / arch).glob("voidkernel.*")):
            report["artifacts"].append({"architecture": arch,
                "path": artifact.relative_to(root).as_posix(), "bytes": artifact.stat().st_size,
                "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()})
    report["passed"] = True
    save()
    print(f"Artifacts and verification: {(output / 'manifest.json').relative_to(root)}", flush=True)


if __name__ == "__main__":
    main()
