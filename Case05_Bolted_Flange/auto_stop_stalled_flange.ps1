# Case 05 flange segment: watcher. Checks every 5 minutes. A run is stopped ("abaqus terminate") when
#  (a) its last STALL_STEPS increments each moved the load forward by less than STALL_DT (fraction of the load step), or
#  (b) its .sta file has not changed for STALE_MIN minutes while the job is still running.
# Every action is written to results_flange\auto_stop_log.txt. Close the window to stop watching.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dir  = Join-Path $here 'results_flange'
$abq  = 'C:\SIMULIA\Commands\abq2024hf9.bat'
if (-not (Test-Path $abq)) { $abq = 'C:\SIMULIA\Commands\abq2024.bat' }
$STALL_STEPS = 20
$STALL_DT    = 1e-5      # fraction of the load step
$STALE_MIN   = 30
$jobs = 'FL_TENSION','FL_COMPRESSION','FL_TENSION_fine','FL_COMPRESSION_fine'
$stopped = @{}
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
$logf = Join-Path $dir 'auto_stop_log.txt'
function Log($m) { $l = (Get-Date -Format 'yyyy-MM-dd HH:mm') + '  ' + $m; Write-Host $l; Add-Content -Path $logf -Value $l }
Log 'watcher started'
while ($true) {
  $running = 0
  foreach ($j in $jobs) {
    $sta = Join-Path $dir ($j + '.sta'); $lck = Join-Path $dir ($j + '.lck')
    if (-not (Test-Path $lck) -or -not (Test-Path $sta)) { continue }
    $running++
    if ($stopped.ContainsKey($j)) { continue }
    $age = ((Get-Date) - (Get-Item $sta).LastWriteTime).TotalMinutes
    $dts = @()
    foreach ($ln in (Get-Content $sta)) {
      $t = ($ln.Trim() -split '\s+')
      if ($t.Count -ge 8 -and $t[0] -eq '3' -and $t[1] -match '^\d+$') {
        $v = $t[$t.Count - 1]
        if ($v -match '^-?[0-9.]+(E[-+]?[0-9]+)?$') { $dts += [double]$v }
      }
    }
    $why = ''
    if ($dts.Count -ge $STALL_STEPS) {
      $last = $dts[($dts.Count - $STALL_STEPS)..($dts.Count - 1)]
      if (@($last | Where-Object { $_ -lt $STALL_DT }).Count -eq $STALL_STEPS) { $why = ('last {0} increments each < {1} of the load step' -f $STALL_STEPS, $STALL_DT) }
    }
    if ($age -gt $STALE_MIN) { $why = ('.sta file not updated for {0:N0} minutes' -f $age) }
    if ($why -ne '') {
      Log ('{0}: {1} -> stopping it' -f $j, $why)
      Push-Location $dir
      & cmd /c ('"' + $abq + '" terminate job=' + $j) | Out-Null
      Pop-Location
      $stopped[$j] = $true
    }
  }
  $left = @($jobs | Where-Object { -not (Test-Path (Join-Path $dir ($_ + '.sta'))) }).Count
  if ($running -eq 0 -and $left -eq 0) { Log 'all runs have ended - watcher finished'; break }
  Start-Sleep -Seconds 300
}
