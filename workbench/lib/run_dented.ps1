# Dented validation tubes: bow added by release found on a coarse mesh, then the production-mesh run. One after another; finished ones are skipped.
param([string[]]$Ids)
$lib=$PSScriptRoot; $v="$(Split-Path $lib)\validation"; $mem=New-Object System.Diagnostics.PerformanceCounter("Memory","Available MBytes")
function Read-Result($t){ try{ Get-Content "$v\$t.json" -Raw -ErrorAction Stop | ConvertFrom-Json }catch{ $null } }
function Wait-Solver { $n=0; while(@(Get-Process ANSYS,AnsysWBU,AnsysFW -ErrorAction SilentlyContinue).Count -and $n -lt 60){Start-Sleep 1;$n++} }
function Start-Tube($t,$stage,$limit){ $x=python -I "$lib\make_rel.py" $v $t $stage; "$(Get-Date -Format HH:mm:ss) $x" | Out-Host; $tag=($x -split ' ')[0]; Wait-Solver
  $r=& "$lib\run_dent.ps1" -Cfg "$v\${tag}_cfg.json" -Script cont_mech_next.py -TimeoutS $limit; $r | Out-File "$v\${tag}_run.txt" -Encoding utf8 }
foreach($t in $Ids){
  if((Read-Result "${t}_rol").ok){"${t}_rol already done"; continue}
  if($mem.NextValue() -lt 2500){"$(Get-Date -Format HH:mm:ss) under 2.5 GB available, stopping before $t"; exit 3}
  if((Get-PSDrive C).Free -lt 40GB){"under 40 GB free disk, stopping before $t"; exit 4}
  Start-Tube $t A 1200; $a=Read-Result "${t}_rolA"
  if($null -eq $a.total_bow_mm){"$(Get-Date -Format HH:mm:ss) $t dent run FAILED: $(($a.error -split "`n")[-2])"; continue}
  "$(Get-Date -Format HH:mm:ss) $t denting adds $([math]::Round($a.total_bow_mm-$a.cfg.bow_before_mm,3)) mm of bow, total $([math]::Round($a.total_bow_mm,3)) measured $($a.cfg.bow_wanted_mm)"
  foreach($stage in 'B','C'){
    Start-Tube $t $stage 7800; $b=Read-Result "${t}_rol"
    if($null -eq $b.total_bow_mm){"$(Get-Date -Format HH:mm:ss) $t FAILED: $(($b.error -split "`n")[-2])"; break}
    $w=$b.cfg.bow_wanted_mm; $d=[math]::Abs($b.total_bow_mm-$w); $good=$d -le [math]::Max(0.05*$w,0.1)
    "$(Get-Date -Format HH:mm:ss) $t peak/Py $($b.peak_over_Py) test $($b.cfg.Pu_over_Py_test) total bow $([math]::Round($b.total_bow_mm,3)) wanted $w within limit=$good ok=$($b.ok)"
    if($good){break}
  }
}
'DENTED QUEUE FINISHED'
