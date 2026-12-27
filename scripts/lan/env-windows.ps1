$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$env:CARGO_HOME = Join-Path $projectRoot '.tools\cargo'
$env:RUSTUP_HOME = Join-Path $projectRoot '.tools\rustup'
$env:PUB_CACHE = Join-Path $projectRoot '.tools\pub-cache'
$env:VCPKG_ROOT = Join-Path $projectRoot '.tools\vcpkg'
$env:PATH = "$(Join-Path $env:CARGO_HOME 'bin');$(Join-Path $projectRoot '.tools\flutter\bin');$env:PATH"
$taskLibclang = Join-Path $projectRoot '.tools\libclang\clang\native'
if (Test-Path -LiteralPath (Join-Path $taskLibclang 'libclang.dll')) {
    $env:LIBCLANG_PATH = $taskLibclang
}
$taskVsWhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (Test-Path -LiteralPath $taskVsWhere) {
    foreach ($taskVsRoot in (& $taskVsWhere -all -products '*' -property installationPath)) {
        $taskCmakeBin = Join-Path $taskVsRoot 'Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin'
        if (Test-Path -LiteralPath (Join-Path $taskCmakeBin 'cmake.exe')) {
            $env:PATH = "$taskCmakeBin;$env:PATH"
            break
        }
    }
}
