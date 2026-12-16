<#
.SYNOPSIS
  Game-day mode for running the worker locally (P-27): start the stack for a game window, keep
  the laptop awake while it runs, and stop it afterwards.

.DESCRIPTION
  powershell -ExecutionPolicy Bypass -File scripts\game-day.ps1 start
      Starts Docker Desktop if needed, builds and starts the stack (cached builds are quick),
      queues the jobs missed while it was off (league syncs; the stats ingest if its 10:00 UTC
      run was missed, which on a Tuesday also queues the retrain), and keeps Windows and the
      screen awake until `stop`. Modern Standby pauses Docker once the screen times out, so the
      screen stays on (dim it if you like). Keep the lid open.
  ... game-day.ps1 stop      Stops the containers (data stays) and lets the laptop sleep again.
  ... game-day.ps1 status    Containers, the keep-awake helper, and the latest job runs.

  Windows (Eastern): Thu ~7 PM to after the night game; Sun ~10 AM to after Monday's night game;
  Tue morning for the stats ingest and retrain.
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("start", "stop", "status")]
    [string]$Command
)

$repo = Split-Path -Parent $PSScriptRoot
$helperScript = Join-Path $env:TEMP "swr-game-day-awake.ps1"

function Test-Docker {
    docker info *> $null
    return $LASTEXITCODE -eq 0
}

function Get-AwakeHelper {
    Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
        Where-Object { $_.CommandLine -like "*swr-game-day-awake.ps1*" }
}

function Start-AwakeHelper {
    if (Get-AwakeHelper) { return }
    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED, as an unsigned decimal (Windows
    # PowerShell 5.1 reads 0x80000003 as a negative Int32). Windows drops the request when this
    # helper process ends.
    Set-Content -Path $helperScript -Encoding UTF8 -Value @'
Add-Type -Name P -Namespace SwrGameDay -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
while ($true) { [void][SwrGameDay.P]::SetThreadExecutionState([uint32]2147483651); Start-Sleep -Seconds 30 }
'@
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$helperScript`""
    )
}

function Stop-AwakeHelper {
    Get-AwakeHelper | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
    Remove-Item $helperScript -ErrorAction SilentlyContinue
}

function Get-WebPort {
    $line = Get-Content (Join-Path $repo ".env") -ErrorAction SilentlyContinue |
        Where-Object { $_ -match '^\s*WEB_PORT\s*=' } | Select-Object -First 1
    if ($line) { return ($line -split '=', 2)[1].Trim() }
    return "3000"
}

Push-Location $repo
try {
    switch ($Command) {
        "start" {
            if (-not (Test-Docker)) {
                Write-Host "Starting Docker Desktop..."
                Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
                $deadline = (Get-Date).AddMinutes(3)
                while (-not (Test-Docker)) {
                    if ((Get-Date) -gt $deadline) { Write-Error "Docker did not start within 3 minutes."; exit 1 }
                    Start-Sleep -Seconds 5
                }
            }
            Start-AwakeHelper
            Write-Host "Keeping the laptop awake (screen on) until: game-day.ps1 stop"
            Add-Type -AssemblyName System.Windows.Forms
            if ([System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne "Online") {
                Write-Warning "On battery: plug in for a long window, the screen stays on."
            }
            Write-Host "Building and starting the stack..."
            docker compose up -d --build
            if ($LASTEXITCODE -ne 0) { Write-Error "docker compose up failed."; exit 1 }
            docker compose exec -T worker python -m app.scripts.catch_up
            if ($LASTEXITCODE -ne 0) { Write-Warning "Catch-up failed; the hourly cron will still run." }
            Write-Host "Game day is on. Web app: http://localhost:$(Get-WebPort)"
        }
        "stop" {
            if (Test-Docker) { docker compose stop }
            Stop-AwakeHelper
            Write-Host "Stack stopped; the laptop can sleep again."
        }
        "status" {
            if (Test-Docker) {
                docker compose ps --format "table {{.Service}}\t{{.Status}}"
                if (-not (docker compose ps -q --status running db)) { Write-Host "Stack is stopped." }
                else { docker compose exec -T db psql -U swr -d swr -c "select id, kind, league_id, status, created_at::timestamp(0) as created from sync_runs order by id desc limit 6" }
            } else {
                Write-Host "Docker is not running."
            }
            Write-Host ("Keep-awake helper: " + $(if (Get-AwakeHelper) { "on" } else { "off" }))
        }
    }
} finally {
    Pop-Location
}
