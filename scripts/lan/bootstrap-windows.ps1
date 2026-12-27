param([switch]$SkipFlutter)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'env-windows.ps1')
$toolRoot = Join-Path $projectRoot '.tools'
$downloads = Join-Path $toolRoot 'downloads'
New-Item -ItemType Directory -Path $downloads -Force | Out-Null

function Get-VerifiedDownload([string]$Uri, [string]$Destination, [string]$Sha256) {
    if (-not (Test-Path -LiteralPath $Destination)) {
        Write-Host "Downloading $Uri"
        & "$env:SystemRoot\System32\curl.exe" --fail --location --retry 2 --output $Destination $Uri
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $Uri" }
    }
    if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -ne $Sha256) {
        throw "SHA-256 mismatch: $Destination. Remove this incomplete download and retry."
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $env:CARGO_HOME 'bin\cargo.exe'))) {
    $installerUrl = 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe'
    $installerHash = ((Invoke-RestMethod "$installerUrl.sha256").Trim() -split '\s+')[0]
    $installer = Join-Path $downloads 'rustup-init.exe'
    Get-VerifiedDownload $installerUrl $installer $installerHash
    & $installer -y --no-modify-path --profile minimal --default-host x86_64-pc-windows-msvc --default-toolchain 1.75.0
    if ($LASTEXITCODE -ne 0) { throw 'Project-local Rust installation failed.' }
}
& (Join-Path $env:CARGO_HOME 'bin\rustc.exe') --version
if ($LASTEXITCODE -ne 0) { throw 'Rust is not ready.' }

if (-not (Test-Path -LiteralPath (Join-Path $toolRoot 'libclang\clang\native\libclang.dll'))) {
    & python -m pip install --only-binary=:all: --no-deps --cache-dir (Join-Path $toolRoot 'pip-cache') --target (Join-Path $toolRoot 'libclang') libclang==15.0.6.1
    if ($LASTEXITCODE -ne 0) { throw 'Project-local libclang installation failed.' }
}

if (-not $SkipFlutter -and -not (Test-Path -LiteralPath (Join-Path $toolRoot 'flutter\bin\flutter.bat'))) {
    $manifest = Invoke-RestMethod 'https://storage.googleapis.com/flutter_infra_release/releases/releases_windows.json'
    $release = $manifest.releases | Where-Object { $_.version -eq '3.24.5' -and $_.channel -eq 'stable' } | Select-Object -First 1
    if (-not $release) { throw 'Pinned Flutter 3.24.5 release was not found.' }
    $archive = Join-Path $downloads 'flutter_windows_3.24.5-stable.zip'
    Get-VerifiedDownload "$($manifest.base_url)/$($release.archive)" $archive $release.sha256
    Write-Host 'Extracting project-local Flutter SDK.'
    Expand-Archive -LiteralPath $archive -DestinationPath $toolRoot
}

Write-Host 'Project-local tools are ready. Source scripts/lan/env-windows.ps1 before building.'
