# Build, mesh and dent one tube. Geometry and solution run in separate Workbench sessions to limit memory.
param([Parameter(Mandatory)][string]$Cfg,[int]$TimeoutS=5400,[string]$Script="dent_mech.py",[string]$Reuse="")
$lib=$PSScriptRoot; $wb=Split-Path $lib; $c=Get-Content -LiteralPath $Cfg -Raw | ConvertFrom-Json; $out=Split-Path $Cfg; $tag=$c.tag; $stamp=Get-Date -Format 'HHmmss'; $proj="$out\${tag}_$stamp.wbpj"
if(@(Get-Process AnsysWBU,AnsysFW,ANSYS -ErrorAction SilentlyContinue).Count){"REFUSED: another Ansys session is running"; exit 2}
if($Reuse){$proj=$Reuse; $lk=($Reuse -replace "\.wbpj$","_files")+"\.lock"; if(Test-Path -LiteralPath $lk){Remove-Item -LiteralPath $lk -Force -Confirm:$false}}   # stale lock of this project; no Ansys session is open at this point
foreach($f in $(if($Reuse){"$out\$tag.json"}else{"$out\${tag}_geom.json","$out\$tag.json"})){if(Test-Path -LiteralPath $f){Remove-Item -LiteralPath $f -Confirm:$false}}
(Get-Content "$lib\geom.py" -Raw).Replace('@CFG@',$Cfg).Replace('@OUT@',"$out\${tag}_geom.json") | Out-File "$out\${tag}_geom.py" -Encoding ascii
(Get-Content "$lib\$Script" -Raw).Replace('@CFG@',$Cfg).Replace('@OUTDIR@',$out) | Out-File "$out\${tag}_dent.py" -Encoding ascii
$head="# encoding: utf-8`r`nimport traceback, json`r`nout = open(r`"@MARK@`", `"w`")`r`ndef log(s):`r`n    out.write(str(s) + `"\n`"); out.flush()`r`ntry:`r`n"
$tail="    log(`"DONE`")`r`nexcept Exception:`r`n    log(traceback.format_exc()); log(`"FAILED`")`r`nout.close()`r`n"
$a=@"
    s = GetTemplate(TemplateName="Static Structural", Solver="ANSYS").CreateSystem(); Save(FilePath=r"$proj", Overwrite=True)
    g = s.GetContainer(ComponentName="Geometry"); g.Edit(IsDiscoveryGeometry=True); g.RunScript(ScriptFile=r"$out\${tag}_geom.py", GeometryContainer="Geometry", useAsMacro="true"); g.Exit()
    if '"ok": true' not in open(r"$out\${tag}_geom.json").read(): raise Exception("geometry check failed")
    Save(Overwrite=True)

"@
$b=@"
    Open(FilePath=r"$proj"); s = GetSystem(Name="SYS"); exec(open(r"$lib\material.py").read()); log("STEEL " + set_steel(s, json.loads(open(r"$Cfg").read())))
    s.GetComponent(Name="Model").Refresh(); m = s.GetContainer(ComponentName="Model"); m.Edit(Interactive=False); log("MECHANICAL OPEN")
    m.SendCommand(Language="Python", Command=open(r"$out\${tag}_dent.py").read()); m.Exit(); Save(Overwrite=True)

"@
$n=0; foreach($body in $a,$b){ $n++; if($Reuse -and $n -eq 1){continue}; $mark="$out\${tag}_step$n.txt"; $j="$out\${tag}_step$n.wbjn"; ($head.Replace('@MARK@',$mark)+$body+$tail) | Out-File $j -Encoding ascii
  $r=& "$wb\run_journal.ps1" -Journal $j -Marker $mark -TimeoutS $TimeoutS -StallS $TimeoutS; $r | Select-Object -First 1; if($n -eq 1 -and (Get-Content $mark -Tail 1) -ne 'DONE' -and -not (Test-Path "$out\${tag}_geom.json")){ 'geometry script did not run, one repeat'; Start-Sleep 10; $r=& "$wb\run_journal.ps1" -Journal $j -Marker $mark -TimeoutS $TimeoutS -StallS $TimeoutS; $r | Select-Object -First 1 }; if((Get-Content $mark -Tail 1) -ne 'DONE'){$r; "FAILED at step $n"; exit 1} }
"project=$proj"; if(Test-Path "$out\$tag.json"){Get-Content "$out\$tag.json" -Raw}else{'NO RESULT FILE'}
