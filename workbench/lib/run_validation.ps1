# Runs validation tubes one after another. Finished runs (ok = true) are skipped, so it can be restarted at any time.
param([string[]]$Ids,[int]$TimeoutS=5400)
$lib=$PSScriptRoot; $v="$(Split-Path $lib)\validation"
function Test-Ok($f){ (Test-Path -LiteralPath $f) -and ((Get-Content -LiteralPath $f -Raw | ConvertFrom-Json).ok -eq $true) }
foreach($id in $Ids){
  $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
  if($free -lt 2.5){"STOPPED before $id`: only {0:n1} GB free" -f $free; exit 3}
  $dent=Test-Path "$v\${id}_comp.json.cfg"
  foreach($t in @($id)+$(if($dent){"${id}_comp"})){
    if(Test-Ok "$v\$t.json"){"$t already done"; continue}
    Copy-Item "$v\$t.json.cfg" "$v\${t}_cfg.json" -Force; $t0=Get-Date
    if($t -like '*_comp'){
      $proj=Get-ChildItem "$v\${id}_*.wbpj" | Where-Object Name -match "^${id}_\d{6}\.wbpj$" | Sort-Object LastWriteTime | Select-Object -Last 1
      $r=& "$lib\run_comp.ps1" -Cfg "$v\${t}_cfg.json" -Proj $proj.FullName -TimeoutS $TimeoutS
    } else { $r=& "$lib\run_dent.ps1" -Cfg "$v\${t}_cfg.json" -Script $(if($dent){'dent_mech.py'}else{'flat_mech.py'}) -TimeoutS $TimeoutS }
    $ok=Test-Ok "$v\$t.json"; "{0:HH:mm:ss} {1} ok={2} {3:n1} min" -f (Get-Date),$t,$ok,((Get-Date)-$t0).TotalMinutes
    if(-not $ok){ $r | Out-File "$v\${t}_fail.txt" -Encoding utf8; "  see ${t}_fail.txt"; if($r -match 'LOWMEM'){exit 3}; break }
  }
}
'QUEUE FINISHED'
