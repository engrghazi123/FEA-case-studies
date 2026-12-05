# Watcher for the Case 10 S8 runs (night 2-3 Dec): AXIAL COMPRESSION (results_dt_axial) and the bending re-runs of the
# 3 long perfect tubes with a smaller arc length (results_dt_long, jobs ending in _R). Same rules as the earlier watchers.
# Every 5 minutes:
#   rule 1: a Riks run whose last STALL_STEPS steps each changed the load factor by less than STALL_DLPF (after it
#           reached MIN_LPF) is stopped with "abaqus terminate" - its peak is already stored;
#   rule 2: a run whose load factor has fallen more than DROP (15 %) below its highest value is stopped - the peak is
#           clearly passed and stored, the rest is only the collapse path.
# The 3 re-runs (_R) take smaller steps, so for them rule 1 waits for 12 tiny steps instead of 6.
# Each action is written to results_dt_axial\auto_stop_log_S8.txt.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$abq  = 'C:\SIMULIA\Commands\abq2024hf9.bat'
if (-not (Test-Path $abq)) { $abq = 'C:\SIMULIA\Commands\abq2024.bat' }
$STALL_STEPS = 6
$STALL_DLPF  = 1e-4
$MIN_LPF     = 0.3
$DROP        = 0.15
$targets = @()
foreach ($j in 'DT080_A_AX','DT080_C_AX','DT080_GMNA_AX','DT240_A_AX','DT240_C_AX','DT240_GMNA_AX','DT160_A_AX','DT120_A_AX','DT120_C_AX','DT120_GMNA_AX','DT200_A_AX','DT200_C_AX','DT200_GMNA_AX','DT160_C_AX','DT160_GMNA_AX') {
  $targets += ,@((Join-Path $here 'results_dt_axial'), $j) }
foreach ($j in 'DT120_GMNA_L4_R','DT160_GMNA_L4_R','DT240_GMNA_L4_R') {
  $targets += ,@((Join-Path $here 'results_dt_long'), $j) }
$stopped = @{}
$logdir = Join-Path $here 'results_dt_axial'
if (-not (Test-Path $logdir)) { New-Item -ItemType Directory -Path $logdir | Out-Null }
$logf = Join-Path $logdir 'auto_stop_log_S8.txt'
function Log($m) { $l = (Get-Date -Format 'yyyy-MM-dd HH:mm') + '  ' + $m; Write-Host $l; Add-Content -Path $logf -Value $l }
Log 'S8 watcher started'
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
    $ns = $STALL_STEPS
    if ($j -like '*_R') { $ns = 2 * $STALL_STEPS }   # re-runs use a smaller arc length: wait for 12 tiny steps, not 6
    if ($rows.Count -lt $ns + 5) { continue }
    $last = $rows[($rows.Count - $ns)..($rows.Count - 1)]
    $small = @($last | Where-Object { [math]::Abs($_[1]) -lt $STALL_DLPF }).Count
    $maxl = ($rows | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    $nowl = $rows[$rows.Count - 1][0]
    $why = ''
    if ($small -eq $ns -and $maxl -ge $MIN_LPF) {
      $why = ('last {0} steps each changed the load factor by < {1} (max so far {2})' -f $ns, $STALL_DLPF, $maxl) }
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
  if ($running -eq 0 -and $left -eq 0) { Log 'all runs have ended - S8 watcher finished'; break }
  Start-Sleep -Seconds 300
}
