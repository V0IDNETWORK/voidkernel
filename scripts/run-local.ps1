[CmdletBinding()]
param(
    [ValidateSet('x86_64', 'aarch64', 'riscv64')]
    [string]$Arch = 'x86_64',
    [ValidateSet('bios', 'uefi')]
    [string]$Firmware = 'bios',
    [string]$Distro = 'Ubuntu',
    [string]$BuildRoot = 'build/local',
    [switch]$Headless,
    [switch]$Detach
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$linuxRoot = & wsl.exe -d $Distro --exec wslpath -u $projectRoot
if ($LASTEXITCODE -ne 0) { throw 'Cannot access the project in WSL.' }
$arguments = @('-d', $Distro, '--cd', $linuxRoot.Trim(), '--exec', 'python3',
    'tools/run_local.py', '--arch', $Arch, '--firmware', $Firmware, '--build-root', $BuildRoot)
if ($Headless) { $arguments += '--headless' }
if ($Detach) { $arguments += '--detach' }
& wsl.exe @arguments
if ($LASTEXITCODE -ne 0) { throw ('QEMU exited with code ' + $LASTEXITCODE) }
