# Compress a dented tube. -Proj is the solved dent project; it is copied, never changed.
param([Parameter(Mandatory)][string]$Cfg,[Parameter(Mandatory)][string]$Proj,[int]$TimeoutS=5400)
$lib=$PSScriptRoot; $wb=Split-Path $lib; $c=Get-Content -LiteralPath $Cfg -Raw | ConvertFrom-Json; $out=Split-Path $Cfg; $tag=$c.tag; $new="$out\${tag}_$(Get-Date -Format 'HHmmss').wbpj"
if(@(Get-Process AnsysWBU,AnsysFW,ANSYS -ErrorAction SilentlyContinue).Count){"REFUSED: another Ansys session is running"; exit 2}
if(-not (Test-Path -LiteralPath $Proj)){"NO DENT PROJECT $Proj"; exit 1}
if(Test-Path -LiteralPath "$out\$tag.json"){Remove-Item -LiteralPath "$out\$tag.json" -Confirm:$false}
(Get-Content "$lib\comp_mech.py" -Raw).Replace('@CFG@',$Cfg).Replace('@OUTDIR@',$out) | Out-File "$out\${tag}_mech.py" -Encoding ascii
$mark="$out\${tag}_step.txt"; $j="$out\${tag}_step.wbjn"
@"
# encoding: utf-8
import traceback, json
out = open(r"$mark", "w")
def log(s):
    out.write(str(s) + "\n"); out.flush()
try:
    Open(FilePath=r"$Proj"); Save(FilePath=r"$new", Overwrite=True); s1 = GetSystem(Name="SYS")
    s2 = GetTemplate(TemplateName="Static Structural", Solver="ANSYS").CreateSystem(Position="Right", RelativeTo=s1)
    exec(open(r"$lib\material.py").read()); log("STEEL " + set_steel(s2, json.loads(open(r"$Cfg").read())))
    m2 = s2.GetComponent(Name="Model"); s1.GetComponent(Name="Solution").TransferData(TargetComponent=m2)
    m2.Update(AllDependencies=True); c2 = s2.GetContainer(ComponentName="Model"); c2.Edit(Interactive=False); log("MECHANICAL OPEN")
    c2.SendCommand(Language="Python", Command=open(r"$out\${tag}_mech.py").read()); c2.Exit(); Save(Overwrite=True); log("DONE")
except Exception:
    log(traceback.format_exc()); log("FAILED")
out.close()
"@ | Out-File $j -Encoding ascii
$r=& "$wb\run_journal.ps1" -Journal $j -Marker $mark -TimeoutS $TimeoutS -StallS $TimeoutS; $r | Select-Object -First 1
"project=$new"; if((Get-Content $mark -Tail 1) -ne 'DONE'){$r; "FAILED"; exit 1}
if(Test-Path "$out\$tag.json"){Get-Content "$out\$tag.json" -Raw}else{'NO RESULT FILE'}
