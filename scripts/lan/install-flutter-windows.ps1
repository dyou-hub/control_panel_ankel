param([Parameter(Mandatory)][string]$Version)

$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_OS -ne 'Windows') {
    throw 'This SDK setup script is for Windows GitHub runners.'
}
$taskManifest = Invoke-RestMethod 'https://storage.googleapis.com/flutter_infra_release/releases/releases_windows.json'
$taskRelease = $taskManifest.releases | Where-Object {
    $_.version -eq $Version -and $_.channel -eq 'stable' -and
    (-not $_.dart_sdk_arch -or $_.dart_sdk_arch -eq 'x64')
} | Select-Object -First 1
if (-not $taskRelease) { throw "The pinned Windows x64 Flutter SDK was not found: $Version" }
$taskArchive = Join-Path $env:RUNNER_TEMP "flutter-$Version-windows-x64.zip"
$taskSdkDirectory = Join-Path $env:RUNNER_TEMP "lan-flutter-$Version"
$taskFlutterRoot = Join-Path $taskSdkDirectory 'flutter'
& curl.exe --fail --location --retry 3 --output $taskArchive "$($taskManifest.base_url)/$($taskRelease.archive)"
if ($LASTEXITCODE -ne 0) { throw 'Flutter SDK download failed.' }
if ((Get-FileHash -LiteralPath $taskArchive -Algorithm SHA256).Hash -ne $taskRelease.sha256) {
    throw 'Flutter SDK SHA-256 verification failed.'
}
Expand-Archive -LiteralPath $taskArchive -DestinationPath $taskSdkDirectory
if (-not (Test-Path -LiteralPath (Join-Path $taskFlutterRoot 'bin\flutter.bat'))) {
    throw 'The verified Flutter archive did not produce a usable SDK.'
}
$taskPubCache = Join-Path $env:RUNNER_TEMP 'lan-pub-cache'
"FLUTTER_ROOT=$taskFlutterRoot" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
"PUB_CACHE=$taskPubCache" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
"$taskFlutterRoot\bin" | Out-File -FilePath $env:GITHUB_PATH -Encoding utf8 -Append
"$taskFlutterRoot\bin\cache\dart-sdk\bin" | Out-File -FilePath $env:GITHUB_PATH -Encoding utf8 -Append
"$taskPubCache\bin" | Out-File -FilePath $env:GITHUB_PATH -Encoding utf8 -Append
"CACHE-PATH=$taskFlutterRoot" | Out-File -FilePath $env:GITHUB_OUTPUT -Encoding utf8 -Append
& (Join-Path $taskFlutterRoot 'bin\flutter.bat') --suppress-analytics --version
if ($LASTEXITCODE -ne 0) { throw 'Flutter SDK startup failed.' }
