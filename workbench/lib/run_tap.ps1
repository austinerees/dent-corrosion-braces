# TAP 143 tubes with both defects: A = dent on a coarse mesh, P = dent on the final mesh (press travel, free end position and rotation), B = full run. Finished tubes are skipped.
param([string[]]$Ids,[string[]]$Stages=@('A','P','B'))
$lib=$PSScriptRoot; $v="$(Split-Path $lib)\validation"
function Read-Result($t){ try{ Get-Content "$v\$t.json" -Raw -ErrorAction Stop | ConvertFrom-Json }catch{ $null } }
foreach($i in $Ids){
  if((Read-Result "TAP_$i").ok){"TAP_$i already done"; continue}
  foreach($s in $Stages){
    $n=0; while(@(Get-Process ANSYS,AnsysWBU,AnsysFW -ErrorAction SilentlyContinue).Count -and $n -lt 120){Start-Sleep 1;$n++}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB -lt 2.5){"too little memory before TAP_$i $s"; exit 3}
    python -I "$lib\make_tap.py" $i $s | Out-Null; if($LASTEXITCODE){"settings failed for TAP_$i $s"; exit 1}
    $tag="TAP_$i"+$(if($s -eq 'B'){''}else{"_$s"}); "$(Get-Date -Format HH:mm:ss) start $tag"
    & "$lib\run_dent.ps1" -Cfg "$v\${tag}_cfg.json" -Script cont_mech_next.py -TimeoutS $(if($s -eq 'A'){1500}elseif($s -eq 'P'){3600}else{9000}) | Out-File "$v\${tag}_run.txt" -Encoding utf8
    $r=Read-Result $tag; if($null -eq $r.total_bow_mm){"$(Get-Date -Format HH:mm:ss) $tag FAILED: $(($r.error -split "`n")[-2])"; break}
    "$(Get-Date -Format HH:mm:ss) $tag dent $($r.tries[-1][1]) of $($r.cfg.target_mm) bow $($r.total_bow_mm) peak/Py $($r.peak_over_Py) test $($r.cfg.Pu_over_Py_test) ok=$($r.ok)"
  }
}
exit 0
