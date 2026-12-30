# VPM - VOID Package Manager

VPM is currently a Python orchestration CLI in userland/vpm.py. Native operations
invoke pacman, which supplies libalpm dependency handling and package transactions;
VPM does not yet provide direct libalpm bindings or a complete independent package
format. Package Studio is the Qt/QML front end for implemented actions.

## Backends and commands

| Source | Execution domain | Current backend |
|---|---|---|
| arch, default | native VOID Linux root | pacman/libalpm |
| ubuntu | separate rootless container void-ubuntu | APT/DPKG |
| kali | separate rootless container void-kali | APT/DPKG |

Examples inside VOID OS, after guest acceptance and with network access:

    vpm list-sources
    vpm doctor
    vpm search vim
    vpm info vim
    vpm list
    sudo vpm install --source arch vim
    sudo vpm remove --source arch vim
    sudo vpm update --source arch
    vpm history
    sudo vpm history

Native update and upgrade both perform a full pacman -Syu, avoiding an intentional
partial-upgrade command. Mutations require a VOID target marker and native changes
require privilege; installing on WSL does not count as installing in VOID.

Future compatibility acceptance uses the implemented commands as a regular user:

    vpm env create ubuntu
    vpm update --source ubuntu
    vpm install --source ubuntu curl
    vpm run --source ubuntu -- curl --version
    vpm env create kali
    vpm update --source kali
    vpm install --source kali nmap
    vpm run --source kali -- nmap --version

Run --help for exact argument support. Environment startup and package execution
are not yet recorded as passed guest acceptance. Containers use separate roots,
package databases and keyrings. Creation pulls a named OCI image then creates the
container from its resolved digest; content identity is not publisher-signature
verification. Resources are limited and no host home/device mounts are requested.

## Safety and transaction evidence

Package identifiers and argv are validated. Native signature policy is resolved
through pacman-conf, including repository overrides/includes; insecure package
signature settings fail the guard. Underlying package managers still own dependency,
architecture, lock and signature decisions.
VPM records private atomic transaction journals under /var/lib/void-vpm for native
root operations or the user's local state directory. Started/interrupted outcomes
must be reconciled before retry; a timeout is not proof the package process stopped.
There is no automatic retry or implemented rollback.

The GUI delegates native authentication/output to a real terminal. This is not a
finished privileged background service or full transaction/progress UI. APT
verification relies on the environment's configured independent archive trust;
image provenance and malicious trust-policy tests remain additional gates.

## Not completed

Signed native VOID archive format, curated repositories, automatic rollback,
security advisories, cross-source global search, desktop-entry export, GUI portal
permissions, complete installed/available/unsupported classification and mirror
ranking/failover remain planned. The current mirror action displays configuration;
it does not perform speed/freshness tests. No successful three-source installation
program is claimed solely because these backends exist in source.

See [repositories](VOID_REPOSITORIES.md), [compatibility](VOID_COMPATIBILITY.md),
[desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md) and
[QA report](VOID_QA_REPORT.md).
