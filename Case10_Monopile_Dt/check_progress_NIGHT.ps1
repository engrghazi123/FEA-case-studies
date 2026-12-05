# NIGHT runs (1 Dec): progress of the Case 03 door runs and the Case 10 D/t runs (reads the .sta files).
# Double-click check_progress_NIGHT.bat any time; it only reads files and does not disturb the running jobs.
$ErrorActionPreference = 'SilentlyContinue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$d3 = Join-Path $here '..\Case03_IEA15MW_Tower\results_step7'
$d10 = Join-Path $here 'results_dt'
$jobs = @(
  @{Dir=$d3;  Name='DOOR_W_ALL_A_DIST';      Win='s1'; Max=150; Ref='no door 1.6704'; What='door, no frame, class A'},
  @{Dir=$d3;  Name='DOOR_W_ALL_C_DIST';      Win='s1'; Max=150; Ref='no door 1.3586'; What='door, no frame, class C'},
  @{Dir=$d3;  Name='DOORFR_W_ALL_A_DIST';    Win='s2'; Max=150; Ref='no door 1.6704'; What='door + frame, class A'},
  @{Dir=$d3;  Name='DOORFR_W_ALL_C_DIST';    Win='s2'; Max=150; Ref='no door 1.3586'; What='door + frame, class C'},
  @{Dir=$d3;  Name='DOOR_W_ALL_A_DIST_fine'; Win='s2'; Max=150; Ref='normal mesh run'; What='door mesh check (A)'}
)
foreach ($n in 'DT080_A','DT160_A','DT240_A','DT120_C','DT200_C','DT080_GMNA','DT160_GMNA','DT240_GMNA') {
  $jobs += @{Dir=$d10; Name=$n; Win='s1'; Max=250; Ref='M / M_pl'; What='tube D/t ' + [int]$n.Substring(2,3) + ', ' + $n.Split('_')[1]} }
foreach ($n in 'DT120_A','DT200_A','DT080_C','DT160_C','DT240_C','DT120_GMNA','DT200_GMNA') {
  $jobs += @{Dir=$d10; Name=$n; Win='s2'; Max=250; Ref='M / M_pl'; What='tube D/t ' + [int]$n.Substring(2,3) + ', ' + $n.Split('_')[1]} }
Write-Host ''
Write-Host ('NIGHT runs progress   ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
Write-Host ''
$fmt = '{0,-23} {1,-3} {2,-24} {3,-9} {4,-8} {5,-8} {6,-8} {7,-11} {8}'
Write-Host ($fmt -f 'Run','Win','What','Status','Steps','LPF now','LPF max','last step','Note')
Write-Host ('-' * 125)
$done = 0
foreach ($j in $jobs) {
  $sta = Join-Path $j.Dir ($j.Name + '.sta')
  $lck = Join-Path $j.Dir ($j.Name + '.lck')
  $status = 'waiting'; $inc = 0; $now = ''; $max = ''; $note = ''; $dl = ''
  if (Test-Path $sta) {
    $lines = Get-Content $sta
    $lpf = @()
    foreach ($ln in $lines) {
      $t = ($ln.Trim() -split '\s+')
      if ($t.Count -ge 7 -and $t[0] -eq '1' -and $t[1] -match '^\d+$' -and $t[2] -match '^\d+$') {
        $nums = @($t | Where-Object { $_ -match '^-?[0-9.]+(E[-+]?[0-9]+)?$' })
        if ($nums.Count -ge 7) { $inc = [int]$t[1]; $lpf += [double]$nums[$nums.Count - 2]; $dl = $nums[$nums.Count - 1] }
      }
    }
    $txt = ($lines -join ' ').ToUpper()
    if ($txt -match 'COMPLETED SUCCESSFULLY') { $status = 'finished' }
    elseif (Test-Path $lck) { $status = 'running' }
    else { $status = 'ended' }
    if ($lpf.Count -gt 0) {
      $m = ($lpf | Measure-Object -Maximum).Maximum
      $now = '{0:N4}' -f $lpf[$lpf.Count - 1]
      $max = '{0:N4}' -f $m
      if ($lpf[$lpf.Count - 1] -lt $m - 0.005) { $note = 'peak passed (' + $j.Ref + ')' }
      elseif ($status -eq 'running') { $note = 'still rising' }
      else { $note = '(' + $j.Ref + ')' }
    }
    if ($status -ne 'running') { $done++ }
  }
  Write-Host ($fmt -f $j.Name, $j.Win, $j.What, $status, ('{0}/{1}' -f $inc, $j.Max), $now, $max, $dl, $note)
}
Write-Host ('-' * 125)
Write-Host ('{0} of {1} runs ended. "ended" without "finished" is normal after the peak, or when the watcher stopped a run at its peak.' -f $done, $jobs.Count)
Write-Host 'Door runs: LPF = load factor of the tower load. Tube runs: LPF = moment / plastic moment M_pl.'
Write-Host ''
foreach ($f in @((Join-Path $d3 'run_log_s1.txt'), (Join-Path $d3 'run_log_s2.txt'), (Join-Path $d10 'run_log_s1.txt'), (Join-Path $d10 'run_log_s2.txt'))) {
  if (Test-Path $f) { Write-Host ('Last line of ' + $f.Replace($here, '.') + ': ' + (Get-Content $f | Select-Object -Last 1)) }
}
$w = Join-Path $d10 'auto_stop_log_NIGHT.txt'
if (Test-Path $w) { Write-Host ''; Write-Host 'Watcher log:'; Get-Content $w | Select-Object -Last 6 }
Write-Host ''
