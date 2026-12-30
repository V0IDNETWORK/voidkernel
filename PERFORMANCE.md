# Performance evidence

Claims require measurements tied to exact artifacts. No Kali/Arch superiority
claim is supported. A serial research kernel is not a desktop benchmark.

The acceptance harness records ISO SHA256, q35/KVM, two vCPUs, RAM, VirtIO devices,
firmware and storage. Guest probes sample CPU and `MemTotal - MemAvailable` ten
times at one-second intervals after desktop settling. Seven process-launch times
are retained for true, Python and Bash. These are emulated-system measurements,
not compositor-frame-time or physical-hardware benchmarks. Boot-to-authenticated
serial-login timing includes firmware, bootloader and authentication overhead.

The first baseline measured network, TLS, compiler and packages. A fixed Wayland
socket assumption caused a test failure despite a running desktop screenshot.
Preserve the failed attempt and repeat the corrected probe before validated
comparisons. WSL allocation/connection errors are environment failures.

The candidate moves the control center from autostart to on-demand launch while
keeping the application installed. Measure comparable sessions under identical VM
settings before claiming an improvement. Heavy tools, containers and AI must not
become unrequested background services. Scheduler, I/O, GPU, throughput, power and
compositor benchmarking remain Planned.

## 2026-12-30 local readings

Two BIOS live boots, q35 KVM, 2304 MiB, two vCPUs and a fresh blank disk each.
Use acceptance-baseline-05 (old d36d91ad) and -06 (RC4 78123998). Serial time
is not time to an interactive desktop.

| Guest | Serial login s | Used MiB median | CPU mean | true ms | Python ms | Bash ms |
|---|---:|---:|---:|---:|---:|---:|
| Previous live image | 52.158 | 734.02 | 99.51% | 37.067 | 513.895 | 36.239 |
| RC4 live | 29.575 | 934.72 | 3.20% | 2.098 | 17.683 | 2.239 |
| RC4 installed BIOS | 94.325 | 985.39 | 31.48% | 3.588 | 14.214 | 1.536 |
| RC4 restored UEFI | 29.542 | 953.47 | 37.69% | 2.497 | 33.887 | 3.659 |

The old session was CPU-saturated, not a reliable idle baseline. Live memory
increased 200.70 MiB. Single runs vary in host load and desktop settling. Do not
attribute differences to a single optimization. In the same installed guest,
opening Glass added 113.03 MiB of system memory use and 7.13 percentage points
of CPU. These are not process RSS or exclusive app CPU. Long-term behavior is unknown.

The installed guest timed tree install at 4.239 s, vpk update at 40.406 s and
removal at 0.417 s. The update included network access and snapshot creation;
no kernel or pacman version changed. No throughput or upgrade-speed claim follows.

## 2026-12-31 local RC5 readings

The [RC5 installation and recovery run](docs/testing/RC5.md) used QEMU q35/KVM,
two vCPUs, 2304 MiB of RAM, a VirtIO GPU and one fresh 20 GiB disk. The ISO
SHA-256 was `c93de51b2142bcb46ab70e36ac55608f5ac9d2238227bc4ee322ca03b2dcec1c`.
Timing ends at authenticated serial login. Desktop readiness was checked
separately. Only the two disk boots have ten one-second samples after settling.

| Phase | Serial login (s) | Median RAM used (MiB) | Mean CPU |
|---|---:|---:|---:|
| BIOS live installer | 35.870 | — | — |
| BIOS installed system | 41.916 | 934.37 | 4.45% |
| UEFI live recovery | 68.228 | — | — |
| UEFI restored system | 83.406 | 914.50 | 4.13% |

In a separate paired measurement on the installed system, opening Control Center
coincided with a rise of 135.19 MiB in system memory use and 7.62 percentage
points in CPU use. These figures include all guest processes.

Installing `tree` 2.3.2-1 took 6.528 s, the update with a read-only snapshot took
41.301 s, and removal took 0.470 s. Kernel and Pacman versions stayed the same.
One run per phase cannot establish an RC4 to RC5 speed change or isolate the
effect of firmware from the differences between installation and recovery.
