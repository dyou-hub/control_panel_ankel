param([switch]$PrepareNativeDependencies)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'env-windows.ps1')
$env:VCPKG_ROOT = Join-Path $projectRoot '.tools\vcpkg'
if ($PrepareNativeDependencies) {
    & (Join-Path $PSScriptRoot 'prepare-native-windows.ps1')
}
foreach ($bridge in @('src\bridge_generated.rs', 'src\bridge_generated.io.rs', 'flutter\lib\generated_bridge.dart')) {
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot $bridge))) {
        throw "Missing $bridge. Download bridge-artifact from the project's GitHub Actions run and extract it into the repository root."
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $env:VCPKG_ROOT 'installed\x64-windows-static\lib'))) {
    throw 'Native libraries are missing. Run scripts/lan/prepare-native-windows.ps1 first.'
}
Push-Location $projectRoot
try {
    Push-Location flutter
    try {
        & flutter.bat pub get --enforce-lockfile
        if ($LASTEXITCODE -ne 0) { throw 'Flutter dependency resolution failed.' }
    } finally { Pop-Location }
    & python build.py --portable --flutter --skip-portable-pack --hwcodec
    if ($LASTEXITCODE -ne 0) { throw 'Windows application build failed.' }
    $release = Join-Path $projectRoot 'flutter\build\windows\x64\runner\Release'
    if (-not (Test-Path -LiteralPath $release)) { throw 'The Windows release directory was not produced.' }
    $destination = Join-Path $projectRoot ('dist\build\Windows\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    New-Item -ItemType Directory -Path $destination -Force | Out-Null
    Copy-Item -LiteralPath $release -Destination (Join-Path $destination 'Portable') -Recurse
    Write-Host "Windows Release build: $destination\Portable\rustdesk.exe"
    Write-Host 'This is a local build, not the assembled Windows + Android release bundle.'
} finally {
    Pop-Location
}
