$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'env-windows.ps1')
$env:VCPKG_ROOT = Join-Path $projectRoot '.tools\vcpkg'
$env:VCPKG_DISABLE_METRICS = '1'
$env:VCPKG_DEFAULT_BINARY_CACHE = Join-Path $projectRoot '.tools\vcpkg-cache'
New-Item -ItemType Directory -Path $env:VCPKG_DEFAULT_BINARY_CACHE -Force | Out-Null
$vcpkgCommit = '9e593bb18ea69cc5095e012465dcd675a822ed0d'
if (-not (Test-Path -LiteralPath (Join-Path $env:VCPKG_ROOT '.git'))) {
    & git clone --filter=blob:none --no-checkout https://github.com/microsoft/vcpkg.git $env:VCPKG_ROOT
    if ($LASTEXITCODE -ne 0) { throw 'Could not download vcpkg.' }
}
$taskVcpkgRevision = & git -C $env:VCPKG_ROOT rev-parse --verify HEAD
if ($LASTEXITCODE -ne 0 -or $taskVcpkgRevision -ne $vcpkgCommit) {
    & git -C $env:VCPKG_ROOT fetch --depth 1 origin $vcpkgCommit
    if ($LASTEXITCODE -ne 0) { throw 'Could not fetch the pinned vcpkg revision.' }
    & git -C $env:VCPKG_ROOT checkout --detach $vcpkgCommit
    if ($LASTEXITCODE -ne 0) { throw 'Could not select the pinned vcpkg revision.' }
}
if (-not (Test-Path -LiteralPath (Join-Path $env:VCPKG_ROOT 'vcpkg.exe'))) {
    & (Join-Path $env:VCPKG_ROOT 'bootstrap-vcpkg.bat') -disableMetrics
    if ($LASTEXITCODE -ne 0) { throw 'Could not bootstrap vcpkg.' }
}
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (Test-Path -LiteralPath $vswhere) {
    $vsPath = & $vswhere -latest -products '*' -version '[17.0,18.0)' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if ($vsPath) { $env:VCPKG_VISUAL_STUDIO_PATH = $vsPath.Trim() }
}
Push-Location $projectRoot
try {
    & (Join-Path $env:VCPKG_ROOT 'vcpkg.exe') install --triplet x64-windows-static "--x-install-root=$($env:VCPKG_ROOT)\installed"
    if ($LASTEXITCODE -ne 0) { throw 'Native dependency build failed.' }
} finally {
    Pop-Location
}
