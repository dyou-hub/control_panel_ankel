param([string]$OutputPath)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $OutputPath) {
    $OutputPath = Join-Path $projectRoot ('dist\source\lan-source-only-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.zip')
}
$archivePath = [System.IO.Path]::GetFullPath($OutputPath)
if (-not $archivePath.StartsWith($projectRoot + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'The source archive must be written inside the project directory.'
}
New-Item -ItemType Directory -Path (Split-Path -Parent $archivePath) -Force | Out-Null
Push-Location $projectRoot
try {
    $tracked = @(& git -c core.quotepath=false ls-files --recurse-submodules)
    if ($LASTEXITCODE -ne 0) { throw 'Could not enumerate tracked source files.' }
    $added = @(& git -c core.quotepath=false ls-files --others --exclude-standard)
    if ($LASTEXITCODE -ne 0) { throw 'Could not enumerate added source files.' }
    $files = @($tracked + $added) | Sort-Object -Unique
    Add-Type -AssemblyName System.IO.Compression
    $stream = [System.IO.File]::Open($archivePath, [System.IO.FileMode]::CreateNew)
    $zip = [System.IO.Compression.ZipArchive]::new($stream, [System.IO.Compression.ZipArchiveMode]::Create)
    $count = 0
    try {
        foreach ($relative in $files) {
            if ($relative -match '(^|/)(\.git|\.tools|\.build|target|dist|__pycache__)(/|$)') { continue }
            if ($relative -match '\.(jks|keystore|p12|pfx|key)$' -or $relative -match '(^|/)(key\.properties|github-secrets\.json)$') {
                throw "Private signing material must not enter a source archive: $relative"
            }
            $source = [System.IO.Path]::GetFullPath((Join-Path $projectRoot $relative))
            if (-not $source.StartsWith($projectRoot + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "Source path escaped the project: $relative"
            }
            if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { continue }
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $source, $relative.Replace('\', '/'), [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
            $count++
        }
    } finally {
        $zip.Dispose()
        $stream.Dispose()
    }
    Write-Host "Source archive: $archivePath"
    Write-Host "Files: $count"
    Write-Host 'Extract the archive before uploading its contents to GitHub. Keep .github and libs/hbb_common.'
} finally {
    Pop-Location
}
