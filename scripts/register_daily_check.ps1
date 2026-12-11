param(
    [string]$RunAt = '09:00',
    [string]$TaskName = 'UptimeMonitorDailyCheck'
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$pythonCandidates = @(
    (Join-Path $projectRoot '.venv\Scripts\python.exe'),
    (Join-Path $projectRoot 'venv\Scripts\python.exe')
)
$pythonExe = $pythonCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $pythonExe) {
    throw 'Python was not found in .venv or venv. Create a project virtual environment first.'
}

$runTime = [datetime]::ParseExact(
    $RunAt,
    'HH:mm',
    [System.Globalization.CultureInfo]::InvariantCulture
)
$action = New-ScheduledTaskAction `
    -Execute $pythonExe `
    -Argument 'manage.py check_sites' `
    -WorkingDirectory $projectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At $runTime
$principal = New-ScheduledTaskPrincipal `
    -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Description 'Checks active websites and emails owners when a site is down.' `
    -Force | Out-Null

Write-Host "Registered '$TaskName' to run daily at $RunAt."
