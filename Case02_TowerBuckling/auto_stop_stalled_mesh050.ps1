# 8-MW tower - coarse-mesh study (mesh 0.5): automatic stop of runs that are stuck at their peak.
# A Riks run that has reached its buckling peak often keeps taking tiny steps (the load factor hardly changes)
# until the increment limit - hours of computing without new information. The peak is already stored.
# This watcher checks every 5 minutes; when the last STALL_STEPS steps of a running job each changed the load
# factor by less than STALL_DLPF, it stops that job with "abaqus terminate". The Step 2 script then reads the
# peak from the result file and starts the next run of that part. Every action is written to auto_stop_log.txt.
# Start with auto_stop_stalled.bat. Close its window to stop watching.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dir  = Join-Path $here 'results_mesh050'
$abq  = 'C:\SIMULIA\Commands\abq2024hf9.bat'
$STALL_STEPS = 6          # this many steps in a row ...
$STALL_DLPF  = 1e-4       # ... each adding less than this to the load factor
$MIN_LPF     = 0.3        # never before the load factor has reached this (start of a run)
$jobs = 'GMNA_LC1','GMNIA_LC1_pA','GMNIA_LC1_pC','GMNIA_LC1_pB'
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
    if ($small -eq $STALL_STEPS -and $maxl -ge $MIN_LPF) {
      Log ('{0}: last {1} steps each changed the load factor by < {2} (max so far {3}) -> stopping it' -f $j, $STALL_STEPS, $STALL_DLPF, $maxl)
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
