# Case 11 watcher. These are LINEAR runs (one increment), so a "stalled load factor" rule does not apply. Rule used
# instead: every 5 minutes, a run that has been running longer than MAX_HOURS is stopped ("abaqus terminate"), so a run
# that hangs (for example short of memory) cannot block the server. Log: auto_stop_log_ornl2.txt
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$abq  = 'C:\SIMULIA\Commands\abq2024hf9.bat'
if (-not (Test-Path $abq)) { $abq = 'C:\SIMULIA\Commands\abq2024.bat' }
$MAX_HOURS = 3.0
$targets = @(@((Join-Path $here 'results_ornl2'), 'ORNL2_P'), @((Join-Path $here 'results_ornl2_fine1.5'), 'ORNL2_P_fine1p5'))
$stopped = @{}
$logf = Join-Path $here 'auto_stop_log_ornl2.txt'
function Log($m) { $l = (Get-Date -Format 'yyyy-MM-dd HH:mm') + '  ' + $m; Write-Host $l; Add-Content -Path $logf -Value $l }
Log 'watcher started'
while ($true) {
  $running = 0
  foreach ($tg in $targets) {
    $dir = $tg[0]; $j = $tg[1]
    $lck = Join-Path $dir ($j + '.lck')
    if (-not (Test-Path $lck)) { continue }
    $running++
    if ($stopped.ContainsKey($j)) { continue }
    $age = ((Get-Date) - (Get-Item $lck).CreationTime).TotalHours
    if ($age -gt $MAX_HOURS) {
      Log ('{0}: running for {1:N1} h (limit {2} h) -> stopping it' -f $j, $age, $MAX_HOURS)
      Push-Location $dir
      & cmd /c ('"' + $abq + '" terminate job=' + $j) | Out-Null
      Pop-Location
      $stopped[$j] = $true
    }
  }
  $done = @($targets | Where-Object { Test-Path (Join-Path $_[0] ($_[1] + '.sta')) }).Count
  if ($running -eq 0 -and $done -eq $targets.Count) { Log 'both runs have ended - watcher finished'; break }
  Start-Sleep -Seconds 300
}
