# Case 10 FOLLOW-UP 2 runs (evening 2 Dec): progress of the long-tube and finer-mesh runs (reads the .sta files).
# Double-click check_progress_EXT2.bat any time; it only reads files and does not disturb the running jobs.
$ErrorActionPreference = 'SilentlyContinue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dl = Join-Path $here 'results_dt_long'
$dm = Join-Path $here 'results_dt_mesh'
$jobs = @(
  @{Dir=$dl; Name='DT080_A_L4';    Win='s3'; Ref='L=2D: 0.9280'; What='D/t 80, class A, L = 4D'},
  @{Dir=$dl; Name='DT080_GMNA_L4'; Win='s3'; Ref='L=2D: 0.9599'; What='D/t 80, perfect, L = 4D'},
  @{Dir=$dl; Name='DT120_C_L4';    Win='s3'; Ref='L=2D: 0.7936'; What='D/t 120, class C, L = 4D'},
  @{Dir=$dl; Name='DT200_A_L4';    Win='s3'; Ref='L=2D: 0.7694'; What='D/t 200, class A, L = 4D'},
  @{Dir=$dl; Name='DT200_GMNA_L4'; Win='s3'; Ref='L=2D: 0.8262'; What='D/t 200, perfect, L = 4D'},
  @{Dir=$dm; Name='DT160_A_M1p5';  Win='s3'; Ref='normal: 0.8068'; What='D/t 160, class A, mesh 1.5x'},
  @{Dir=$dl; Name='DT080_C_L4';    Win='s4'; Ref='L=2D: 0.8793'; What='D/t 80, class C, L = 4D'},
  @{Dir=$dl; Name='DT120_A_L4';    Win='s4'; Ref='L=2D: 0.8682'; What='D/t 120, class A, L = 4D'},
  @{Dir=$dl; Name='DT120_GMNA_L4'; Win='s4'; Ref='L=2D: 0.9172'; What='D/t 120, perfect, L = 4D'},
  @{Dir=$dl; Name='DT200_C_L4';    Win='s4'; Ref='L=2D: 0.6542'; What='D/t 200, class C, L = 4D'},
  @{Dir=$dm; Name='DT160_C_M1p5';  Win='s4'; Ref='normal: 0.7149'; What='D/t 160, class C, mesh 1.5x'}
)
Write-Host ''
Write-Host ('Case 10 follow-up 2 progress   ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
Write-Host ''
$fmt = '{0,-16} {1,-3} {2,-29} {3,-9} {4,-8} {5,-8} {6,-8} {7,-11} {8}'
Write-Host ($fmt -f 'Run','Win','What','Status','Steps','LPF now','LPF max','last step','Note')
Write-Host ('-' * 125)
$done = 0
foreach ($j in $jobs) {
  $sta = Join-Path $j.Dir ($j.Name + '.sta')
  $lck = Join-Path $j.Dir ($j.Name + '.lck')
  $status = 'waiting'; $inc = 0; $now = ''; $max = ''; $note = ''; $dlp = ''
  if (Test-Path $sta) {
    $lines = Get-Content $sta
    $lpf = @()
    foreach ($ln in $lines) {
      $t = ($ln.Trim() -split '\s+')
      if ($t.Count -ge 7 -and $t[0] -eq '1' -and $t[1] -match '^\d+$' -and $t[2] -match '^\d+$') {
        $nums = @($t | Where-Object { $_ -match '^-?[0-9.]+(E[-+]?[0-9]+)?$' })
        if ($nums.Count -ge 7) { $inc = [int]$t[1]; $lpf += [double]$nums[$nums.Count - 2]; $dlp = $nums[$nums.Count - 1] }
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
  Write-Host ($fmt -f $j.Name, $j.Win, $j.What, $status, ('{0}/250' -f $inc), $now, $max, $dlp, $note)
}
Write-Host ('-' * 125)
Write-Host ('{0} of {1} runs ended. "ended" without "finished" is normal after the peak, or when the watcher stopped a run at its peak.' -f $done, $jobs.Count)
Write-Host 'LPF = moment / plastic moment M_pl. The Note column shows the value of the same tube from the first study.'
Write-Host ''
foreach ($f in @((Join-Path $dl 'run_log_s3.txt'), (Join-Path $dl 'run_log_s4.txt'), (Join-Path $dm 'run_log_s3.txt'), (Join-Path $dm 'run_log_s4.txt'))) {
  if (Test-Path $f) { Write-Host ('Last line of ' + $f.Replace($here, '.') + ': ' + (Get-Content $f | Select-Object -Last 1)) }
}
$w = Join-Path $dl 'auto_stop_log_EXT2.txt'
if (Test-Path $w) { Write-Host ''; Write-Host 'Watcher log:'; Get-Content $w | Select-Object -Last 6 }
Write-Host ''
