<#
.SYNOPSIS
  Install a plugin from plugins\<Name>, launch Autograph 2027 with tools\smoke_test.py, wait
  for it to quit, and print the report.

.DESCRIPTION
  Refuses to run while any Autograph is open (it may hold someone's unsaved work).
  Autograph saves its workspace on quit, and the test opens the panel, so the workspace files
  are backed up first and restored afterwards; the saved copy is kept as
  workspace_after_run.workspace in the output folder for inspection.
  Output: %TEMP%\widget_gallery_smoke (report.json, PNGs, Autograph.log, the plugin's own log).

  Mode "open" works for any panel plugin: it opens the panel from the Panels menu, writes
  panel.png, clicks the items named by -Click, reports the text of the items named by -Read
  (both are QML objectName values), and writes panel_after.png. It is the default for every
  plugin except widget_gallery. The other modes are specific to widget_gallery.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools\run-smoke-test.ps1
  powershell -ExecutionPolicy Bypass -File tools\run-smoke-test.ps1 -Name panel_template -PanelLabel "Panel Template" -Click askButton -Read resultLabel,messageLabel
#>
param(
    # Folder under plugins\ to install and test.
    [string]$Name = "widget_gallery",
    # The panel's label: the third argument of registerPanelClass, as shown in the Panels menu.
    [string]$PanelLabel = "Widget Gallery",
    [ValidateSet("open", "full", "noreload", "minimal", "persist_write", "persist_read")][string]$Mode = "full",
    # Mode "open" only: objectNames to click, then objectNames whose text to report.
    [string[]]$Click = @(),
    [string[]]$Read = @(),
    [int]$TimeoutSec = 120,
    # Leave the workspace Autograph saved on quit in place (for persist_write -> persist_read).
    # The pre-run backup stays in %TEMP%\widget_gallery_smoke_ws_backup; restore it by hand.
    [switch]$KeepWorkspace
)
$ErrorActionPreference = "Stop"

if (-not $PSBoundParameters.ContainsKey("Mode") -and $Name -ne "widget_gallery") { $Mode = "open" }
if ($Name -ne "widget_gallery" -and -not $PSBoundParameters.ContainsKey("PanelLabel")) {
    Write-Error "Pass -PanelLabel with the label $Name registers its panel under."; exit 2
}

$running = Get-Process | Where-Object { $_.ProcessName -match '^Autograph' }
if ($running) { Write-Error "Autograph is running (PID $($running.Id -join ', ')). Close it first."; exit 2 }

$out = Join-Path $env:TEMP "widget_gallery_smoke"
$exe = "C:\Program Files\Maxon Autograph 2027\bin\Autograph.exe"
$wsDir = Join-Path $env:LOCALAPPDATA "Maxon\Autograph\Workspaces"
$wsBackup = Join-Path $env:TEMP "widget_gallery_smoke_ws_backup"

& (Join-Path $PSScriptRoot "install-plugin.ps1") -Name $Name | Out-Null

if (-not ($KeepWorkspace -and (Test-Path $wsBackup))) {
    if (Test-Path $wsBackup) { Remove-Item $wsBackup -Recurse -Force }
    Copy-Item $wsDir $wsBackup -Recurse
}

$env:WG_SMOKE_OUT = $out
$env:WG_SMOKE_QUIT = "1"
$env:WG_SMOKE_MODE = $Mode
$env:WG_SMOKE_PANEL = $PanelLabel
$env:WG_SMOKE_CLICK = $Click -join ","
$env:WG_SMOKE_READ = $Read -join ","
$start = Get-Date
Start-Process -FilePath $exe -ArgumentList @("--exe_script", "`"$(Join-Path $PSScriptRoot 'smoke_test.py')`"") | Out-Null

$deadline = $start.AddSeconds($TimeoutSec)
do {
    Start-Sleep -Seconds 1
    $mine = Get-Process | Where-Object { $_.ProcessName -match '^Autograph' -and $_.StartTime -ge $start.AddSeconds(-2) }
} while ($mine -and (Get-Date) -lt $deadline)

if ($mine) {
    Write-Warning "Timed out; closing the Autograph this script started."
    $mine | ForEach-Object { $_.CloseMainWindow() | Out-Null }
    Start-Sleep -Seconds 5
    Get-Process | Where-Object { $_.ProcessName -match '^Autograph' -and $_.StartTime -ge $start.AddSeconds(-2) } | Stop-Process -Force
}

New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item (Join-Path $wsDir "Default.workspace") (Join-Path $out "workspace_after_run.workspace") -ErrorAction SilentlyContinue
if (-not $KeepWorkspace) {
    Remove-Item $wsDir -Recurse -Force
    Copy-Item $wsBackup $wsDir -Recurse
}
Copy-Item (Join-Path $env:LOCALAPPDATA "Maxon\Autograph.log") (Join-Path $out "Autograph.log") -ErrorAction SilentlyContinue
$pluginLog = Join-Path $env:LOCALAPPDATA "Maxon\Autograph-$Name.log"
Copy-Item $pluginLog (Join-Path $out "plugin.log") -ErrorAction SilentlyContinue

"Autograph ran for $([int]((Get-Date) - $start).TotalSeconds)s. Output: $out"
# The crash reporter (Autograph.exe) logs how the real process (Autograph-bin.exe) ended.
# A plugin passes only when this says "finished" with exit code 0.
Get-Content (Join-Path $env:LOCALAPPDATA "Maxon\Autograph_crash_reporter.log") -ErrorAction SilentlyContinue |
    Select-String "exit code" | ForEach-Object { "Exit: " + $_.Line }
"--- Autograph.log lines that mention $Name (QML errors and qWarning output land here)"
Get-Content (Join-Path $out "Autograph.log") -ErrorAction SilentlyContinue | Select-String -SimpleMatch $Name | ForEach-Object { $_.Line }
"--- report.json"
Get-Content (Join-Path $out "report.json") -ErrorAction SilentlyContinue
