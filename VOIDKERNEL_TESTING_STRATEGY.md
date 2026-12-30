# Testing strategy

Tests establish only the behavior they execute. Unit, integration, emulator,
physical hardware and production-readiness gates remain distinct.

`make test` runs actual parser/PMM/string/format code under GCC and Clang
ASan+UBSan, then QEMU BIOS, OVMF split-pflash, and ARM64 virt tests. x86 tests
require boot, PMM, huge-page guard, exception-return, timer and idle markers,
then inject PS/2 input through QMP and assert echo. QEMU process exit, panic,
missing markers and timeouts fail. Temporary firmware variables are private.
Serial logs use a fresh native filesystem path and cannot pass from stale
output left by an earlier run. ARM64 separately requires DTB/boot/idle.

`make prototypes` compiles dormant subsystems but does not validate their
runtime behavior. `make static-analysis` checks the new parser/allocator, not
the entire kernel. `make fuzz` performs a bounded, seeded 10,000-run libFuzzer
ASan/UBSan parser campaign with 512 MiB RSS/2-second input limits. Host sinks
stand in only for output; no privileged instruction is mocked into a hardware
support claim. DWARF structural validation runs with `llvm-dwarfdump --verify`.

Future suites add page-table model tests, allocation failure injection,
exception/stack faults, scheduler fairness/wakeup/priority inversion, safe
user-copy faults, ELF rollback, IPC cancellation, driver reset/unplug, DMA
ownership, network packet corpus/fuzzing, filesystem power-loss simulation,
service crash restart and package rollback. Memory-pressure/stress tests
must report live resource accounting and reproducible seeds.

Use a matrix: x86 desktop VM, x86 laptop policy VM, ARM virt, ARM board, tablet,
phone; memory 2/4/8 GiB plus low bootstrap cases. KVM and VirtualBox are
additional environments, not replacements for TCG or real devices. Physical
power, thermals, suspend, input-to-photon and firmware quirks need real tests.

CI now invokes fail-closed tests with read-only repository permissions and
uploads logs/ELFs/maps even on failure. The workflow has not been observed
running remotely in this workspace. Pin actions/container/toolchain digests
for release reproducibility after selecting the release infrastructure.
Detailed local outcomes: [verification record](docs/testing/VERIFICATION.md).
