# Dented tubes with the denting history kept: dent, unload, compress in one analysis (cont_mech.py). One after another; finished ones are skipped.
param([string[]]$Ids,[int]$TimeoutS=7200,[string]$Script="cont_mech.py")
$lib=$PSScriptRoot; $v="$(Split-Path $lib)\validation"
function Test-Ok($f){ if(Test-Path $f){ try{ return [bool]((Get-Content $f -Raw | ConvertFrom-Json).ok) }catch{} }; return $false }
$mem=New-Object System.Diagnostics.PerformanceCounter("Memory","Available MBytes")
foreach($t in $Ids){
  if(Test-Ok "$v\$t.json"){"$t already done"; continue}
  if($mem.NextValue() -lt 2500){"$(Get-Date -Format HH:mm:ss) under 2.5 GB available, stopping before $t"; exit 3}
  if((Get-PSDrive C).Free -lt 40GB){"under 40 GB free disk, stopping before $t"; exit 4}
  if(Test-Path "$v\$t.json.cfg"){Copy-Item "$v\$t.json.cfg" "$v\${t}_cfg.json" -Force}
  $t0=Get-Date; $r=& "$lib\run_dent.ps1" -Cfg "$v\${t}_cfg.json" -Script $Script -TimeoutS $TimeoutS
  $ok=Test-Ok "$v\$t.json"; "{0:HH:mm:ss} {1} ok={2} {3:n1} min" -f (Get-Date),$t,$ok,((Get-Date)-$t0).TotalMinutes
  if(-not $ok){ $r | Out-File "$v\${t}_fail.txt" -Encoding utf8; "  see ${t}_fail.txt"; if($r -match 'LOWMEM'){exit 3} }
}
'QUEUE FINISHED'
