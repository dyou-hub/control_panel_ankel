$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Push-Location $projectRoot
try {
    $taskInside = & git rev-parse --is-inside-work-tree 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Create your new repository in GitHub Desktop, then copy the extracted source into it first.' }
    $taskPrefix = & git rev-parse --show-prefix
    if ($LASTEXITCODE -ne 0 -or $taskInside -ne 'true' -or $taskPrefix) {
        throw 'The source must be placed directly at the root of your new repository.'
    }
    $taskRemotes = @(& git remote -v)
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect repository remotes.' }
    if ($taskRemotes -match 'github\.com[:/]rustdesk/rustdesk(?:\.git)?(?:\s|$)') {
        throw 'Use the exported source in your own new repository, not the original RustDesk checkout.'
    }
    $taskCandidates = @(& git -c core.quotepath=false ls-files --cached --others --exclude-standard)
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect source files.' }
    foreach ($taskPath in $taskCandidates) {
        if ($taskPath -match '(^|/)(\.tools|\.build|dist)(/|$)' -or
            $taskPath -match '\.(jks|keystore|p12|pfx|key)$' -or
            $taskPath -match '(^|/)(key\.properties|github-secrets\.json)$') {
            throw "Private or generated files must not enter the repository: $taskPath"
        }
    }
    $taskExecutablePaths = @(Get-Content -LiteralPath packaging/lan/executable-files.txt -Encoding UTF8 |
        Where-Object { $_ -and -not $_.StartsWith('#') })
    foreach ($taskPath in $taskExecutablePaths) {
        $taskAbsolute = [IO.Path]::GetFullPath((Join-Path $projectRoot $taskPath))
        if (-not $taskAbsolute.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase) -or
            -not (Test-Path -LiteralPath $taskAbsolute -PathType Leaf)) {
            throw "Required build script is missing or outside the project: $taskPath"
        }
    }
    & git add --all
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage the project source.' }
    & git --literal-pathspecs update-index --chmod=+x -- @taskExecutablePaths
    if ($LASTEXITCODE -ne 0) { throw 'Could not restore executable source file permissions.' }
    Write-Host 'Source files and build script permissions are ready.'
    Write-Host 'Return to GitHub Desktop, review the changes, commit, and publish your repository.'
} finally {
    Pop-Location
}
