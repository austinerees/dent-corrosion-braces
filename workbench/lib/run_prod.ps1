# Production cases, one after another; finished ones are skipped. -Mesh 24|48|72 -Ids case ids of config/cases.csv, or REF for intact and patch-only cases.
param([int]$Mesh,[string[]]$Ids,[int]$TimeoutS=5400)
$lib=$PSScriptRoot; $P="$(Split-Path $lib)\production"; $mem=New-Object System.Diagnostics.PerformanceCounter("Memory","Available MBytes")
function Read-Result($t){ try{ Get-Content "$P\$t.json" -Raw -ErrorAction Stop | ConvertFrom-Json }catch{ $null } }
foreach($i in $Ids){
  $n=0; while(@(Get-Process ANSYS,AnsysWBU,AnsysFW -ErrorAction SilentlyContinue).Count -and $n -lt 120){Start-Sleep 1;$n++}
  $t="${i}_m$Mesh"; if((Read-Result $t).ok){"$t already done"; continue}
  if($mem.NextValue() -lt 2500){"$(Get-Date -Format HH:mm:ss) under 2.5 GB available, stopping before $t"; exit 3}
  if((Get-PSDrive C).Free -lt 40GB){"under 40 GB free disk, stopping before $t"; exit 4}
  $t0=Get-Date
  if($i -match '^D(05|10|15)$' -and -not (Test-Path "$P\${i}-press_m$Mesh.json")){ $pt="${i}-press_m$Mesh"; python -I "$lib\make_prod.py" $Mesh "${i}-press" | Out-Host
    & "$lib\run_dent.ps1" -Cfg "$P\${pt}_cfg.json" -Script cont_mech_next.py -TimeoutS $TimeoutS | Out-File "$P\${pt}_run.txt" -Encoding utf8; $n=0; while(@(Get-Process ANSYS,AnsysWBU,AnsysFW -ErrorAction SilentlyContinue).Count -and $n -lt 120){Start-Sleep 1;$n++} }
  if($i -in 'REF','REF2','MESH','STUB','BOW' -or $i -like 'BOWP_*'){$s='flat_mech.py'}else{$s='cont_mech_next.py'; python -I "$lib\make_prod.py" $Mesh $i | Out-Host}
  & "$lib\run_dent.ps1" -Cfg "$P\${t}_cfg.json" -Script $s -TimeoutS $TimeoutS | Out-File "$P\${t}_run.txt" -Encoding utf8
  $r=Read-Result $t; "{0:HH:mm:ss} {1} ok={2} peak/Py {3} bow {4} dent {5} {6:n1} min {7}" -f (Get-Date),$t,$r.ok,$r.peak_over_Py,$r.total_bow_mm,$(if($r.tries){@($r.tries)[-1][1]}),((Get-Date)-$t0).TotalMinutes,$(if($r.error){($r.error -split "`n")[-2]})
}
'PRODUCTION QUEUE FINISHED'
