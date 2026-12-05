# Watcher for the Case 10 FOLLOW-UP 2 runs (evening 2 Dec): long tubes (results_dt_long) and finer mesh (results_dt_mesh).
# Same rules as the night watcher of 1 Dec. Every 5 minutes:
#   rule 1: a Riks run whose last STALL_STEPS steps each changed the load factor by less than STALL_DLPF (after it
#           reached MIN_LPF) is stopped with "abaqus terminate" - its peak is already stored;
#   rule 2: a run whose load factor has fallen more than DROP (15 %) below its highest value is stopped - the peak is
#           clearly passed and stored, the rest is only the collapse path.
# Each action is written to results_dt_long\auto_stop_log_EXT2.txt.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$abq  = 'C:\SIMULIA\Commands\abq2024hf9.bat'
if (-not (Test-Path $abq)) { $abq = 'C:\SIMULIA\Commands\abq2024.bat' }
$STALL_STEPS = 6
$STALL_DLPF  = 1e-4
$MIN_LPF     = 0.3
$DROP        = 0.15
$targets = @()
foreach ($j in 'DT080_A_L4','DT080_GMNA_L4','DT120_C_L4','DT200_A_L4','DT200_GMNA_L4','DT080_C_L4','DT120_A_L4','DT120_GMNA_L4','DT200_C_L4') {
  $targets += ,@((Join-Path $here 'results_dt_long'), $j) }
foreach ($j in 'DT160_A_M1p5','DT160_C_M1p5') {
  $targets += ,@((Join-Path $here 'results_dt_mesh'), $j) }
$stopped = @{}
$logdir = Join-Path $here 'results_dt_long'
if (-not (Test-Path $logdir)) { New-Item -ItemType Directory -Path $logdir | Out-Null }
$logf = Join-Path $logdir 'auto_stop_log_EXT2.txt'
function Log($m) { $l = (Get-Date -Format 'yyyy-MM-dd HH:mm') + '  ' + $m; Write-Host $l; Add-Content -Path $logf -Value $l }
Log 'follow-up 2 watcher started'
while ($true) {
  $running = 0
  foreach ($tg in $targets) {
    $dir = $tg[0]; $j = $tg[1]
    $sta = Join-Path $dir ($j + '.sta'); $lck = Join-Path $dir ($j + '.lck')
    if (-not (Test-Path $lck) -or -not (Test-Path $sta)) { continue }
    $running++
    if ($stopped.ContainsKey($j)) { continue }
    $rows = @()
    foreach ($ln in (Get-Content $sta)) {
      $t = ($ln.Trim() -split '\s+')
      if ($t.Count -ge 7 -and $t[0] -eq '1' -and $t[1] -match '^\d+$' -and $t[2] -match '^\d+$') {
        $nums = @($t | Where-Object { $_ -match '^-?[0-9.]+(E[-+]?[0-9]+)?$' })
        if ($nums.Count -ge 7) { $rows += ,@([double]$nums[$nums.Count - 2], [double]$nums[$nums.Count - 1]) }
      }
    }
    if ($rows.Count -lt $STALL_STEPS + 5) { continue }
    $last = $rows[($rows.Count - $STALL_STEPS)..($rows.Count - 1)]
    $small = @($last | Where-Object { [math]::Abs($_[1]) -lt $STALL_DLPF }).Count
    $maxl = ($rows | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    $nowl = $rows[$rows.Count - 1][0]
    $why = ''
    if ($small -eq $STALL_STEPS -and $maxl -ge $MIN_LPF) {
      $why = ('last {0} steps each changed the load factor by < {1} (max so far {2})' -f $STALL_STEPS, $STALL_DLPF, $maxl) }
    elseif ($maxl -ge $MIN_LPF -and $nowl -lt (1.0 - $DROP) * $maxl) {
      $why = ('load factor {0} is more than {1} % below its peak {2} (peak passed)' -f $nowl, (100 * $DROP), $maxl) }
    if ($why -ne '') {
      Log ('{0}: {1} -> stopping it' -f $j, $why)
      Push-Location $dir
      & cmd /c ('"' + $abq + '" terminate job=' + $j) | Out-Null
      Pop-Location
      $stopped[$j] = $true
    }
  }
  $left = @($targets | Where-Object { -not (Test-Path (Join-Path $_[0] ($_[1] + '.sta'))) }).Count
  if ($running -eq 0 -and $left -eq 0) { Log 'all runs have ended - follow-up 2 watcher finished'; break }
  Start-Sleep -Seconds 300
}
