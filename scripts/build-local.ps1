[CmdletBinding()]
param(
    [ValidateSet('all', 'x86_64', 'aarch64', 'riscv64')]
    [string]$Arch = 'all',
    [string]$Distro = 'Ubuntu',
    [string]$OutputDirectory = 'build/local',
    [switch]$Validate
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$linuxRoot = & wsl.exe -d $Distro --exec wslpath -u $projectRoot
if ($LASTEXITCODE -ne 0) { throw 'Cannot access the project in WSL.' }
$arguments = @('-d', $Distro, '--cd', $linuxRoot.Trim(), '--exec', 'python3',
    'tools/build_local.py', '--arch', $Arch, '--output', $OutputDirectory)
if ($Validate) { $arguments += '--validate' }
& wsl.exe @arguments
if ($LASTEXITCODE -ne 0) { throw ('Local build failed with exit code ' + $LASTEXITCODE) }
