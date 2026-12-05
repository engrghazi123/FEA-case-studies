# Case 10 S8 runs (night 2-3 Dec): progress of the axial-compression runs and the 3 long-tube re-runs (reads the .sta files).
# Double-click check_progress_S8.bat any time; it only reads files and does not disturb the running jobs.
$ErrorActionPreference = 'SilentlyContinue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$ax = Join-Path $here 'results_dt_axial'
$dl = Join-Path $here 'results_dt_long'
$jobs = @(
  @{Dir=$ax; Name='DT080_A_AX'; Win='s5'; Max=250; Ref='EN A: 0.935'; What='D/t 80, class A, axial'},
  @{Dir=$ax; Name='DT080_C_AX'; Win='s5'; Max=250; Ref='EN C: 0.923'; What='D/t 80, class C, axial'},
  @{Dir=$ax; Name='DT080_GMNA_AX'; Win='s5'; Max=250; Ref='perfect'; What='D/t 80, perfect, axial'},
  @{Dir=$ax; Name='DT240_A_AX'; Win='s5'; Max=250; Ref='EN A: 0.757'; What='D/t 240, class A, axial'},
  @{Dir=$ax; Name='DT240_C_AX'; Win='s5'; Max=250; Ref='EN C: 0.669'; What='D/t 240, class C, axial'},
  @{Dir=$ax; Name='DT240_GMNA_AX'; Win='s5'; Max=250; Ref='perfect'; What='D/t 240, perfect, axial'},
  @{Dir=$ax; Name='DT160_A_AX'; Win='s5'; Max=250; Ref='EN A: 0.832'; What='D/t 160, class A, axial'},
  @{Dir=$ax; Name='DT160_GMNA_AX'; Win='s5'; Max=250; Ref='perfect'; What='D/t 160, perfect, axial'},
  @{Dir=$dl; Name='DT120_GMNA_L4_R'; Win='s5'; Max=600; Ref='first run: >=0.847'; What='D/t 120, perfect, bending, L=4D'},
  @{Dir=$ax; Name='DT120_A_AX'; Win='s6'; Max=250; Ref='EN A: 0.882'; What='D/t 120, class A, axial'},
  @{Dir=$ax; Name='DT120_C_AX'; Win='s6'; Max=250; Ref='EN C: 0.854'; What='D/t 120, class C, axial'},
  @{Dir=$ax; Name='DT120_GMNA_AX'; Win='s6'; Max=250; Ref='perfect'; What='D/t 120, perfect, axial'},
  @{Dir=$ax; Name='DT200_A_AX'; Win='s6'; Max=250; Ref='EN A: 0.793'; What='D/t 200, class A, axial'},
  @{Dir=$ax; Name='DT200_C_AX'; Win='s6'; Max=250; Ref='EN C: 0.726'; What='D/t 200, class C, axial'},
  @{Dir=$ax; Name='DT200_GMNA_AX'; Win='s6'; Max=250; Ref='perfect'; What='D/t 200, perfect, axial'},
  @{Dir=$ax; Name='DT160_C_AX'; Win='s6'; Max=250; Ref='EN C: 0.784'; What='D/t 160, class C, axial'},
  @{Dir=$dl; Name='DT160_GMNA_L4_R'; Win='s6'; Max=600; Ref='first run: >=0.812'; What='D/t 160, perfect, bending, L=4D'},
  @{Dir=$dl; Name='DT240_GMNA_L4_R'; Win='s6'; Max=600; Ref='first run: ~0.796'; What='D/t 240, perfect, bending, L=4D'}
)
Write-Host ''
Write-Host ('Case 10 S8 progress   ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
Write-Host ''
$fmt = '{0,-16} {1,-3} {2,-32} {3,-9} {4,-8} {5,-8} {6,-8} {7,-11} {8}'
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
  Write-Host ($fmt -f $j.Name, $j.Win, $j.What, $status, ('{0}/{1}' -f $inc, $j.Max), $now, $max, $dlp, $note)
}
Write-Host ('-' * 125)
Write-Host ('{0} of {1} runs ended. "ended" without "finished" is normal after the peak, or when the watcher stopped a run at its peak.' -f $done, $jobs.Count)
Write-Host 'LPF: axial runs = N / N_pl (squash load); re-runs (_R) = M / M_pl. Note: the EN 1993-1-6 code value (axial), or the first run of the same tube (re-runs).'
Write-Host ''
foreach ($f in @((Join-Path $ax 'run_log_s5.txt'), (Join-Path $ax 'run_log_s6.txt'), (Join-Path $dl 'run_log_s5.txt'), (Join-Path $dl 'run_log_s6.txt'))) {
  if (Test-Path $f) { Write-Host ('Last line of ' + $f.Replace($here, '.') + ': ' + (Get-Content $f | Select-Object -Last 1)) }
}
$w = Join-Path $ax 'auto_stop_log_S8.txt'
if (Test-Path $w) { Write-Host ''; Write-Host 'Watcher log:'; Get-Content $w | Select-Object -Last 6 }
Write-Host ''
