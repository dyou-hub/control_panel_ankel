param([Parameter(Mandatory)][string]$Installer)

$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'This installation smoke test is for disposable GitHub runners only.' }
$installerPath = (Resolve-Path -LiteralPath $Installer).Path
$taskLog = Join-Path $env:RUNNER_TEMP 'lan-msi-install.log'
$taskInstalled = $false
try {
    $taskProcess = Start-Process -FilePath msiexec.exe -ArgumentList @('/i', ('"' + $installerPath + '"'), '/qn', '/norestart', '/l*v', ('"' + $taskLog + '"')) -WindowStyle Hidden -Wait -PassThru
    if ($taskProcess.ExitCode -notin @(0, 3010)) { throw "MSI installation failed: $($taskProcess.ExitCode)" }
    $taskInstalled = $true
    $taskService = Get-Service -Name RustDesk -ErrorAction Stop
    $taskService.WaitForStatus([System.ServiceProcess.ServiceControllerStatus]::Running, [TimeSpan]::FromSeconds(30))
    $taskApp = Join-Path $env:ProgramFiles 'RustDesk\rustdesk.exe'
    if (-not (Test-Path -LiteralPath $taskApp)) { throw 'The installed Windows application is missing.' }
    $taskReported = (& $taskApp --version | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $taskReported -ne '1.5.5') { throw 'Installed app version check failed.' }
    Write-Host 'PASS: MSI installation, background service startup and installed app version.'
} finally {
    if ($taskInstalled) {
        $taskRemove = Start-Process -FilePath msiexec.exe -ArgumentList @('/x', ('"' + $installerPath + '"'), '/qn', '/norestart') -WindowStyle Hidden -Wait -PassThru
        if ($taskRemove.ExitCode -notin @(0, 3010)) { throw "MSI cleanup failed: $($taskRemove.ExitCode)" }
    }
}
