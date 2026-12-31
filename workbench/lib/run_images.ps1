# Exports pictures of one solved case. -Folder validation|production -Tag <case tag>. Opens the project, never saves it.
param([string]$Folder,[string]$Tag,[string]$Script='field_mech.py')
if($Tag -like 'BOW*'){$Script='field_bow.py'}; $lib=$PSScriptRoot; $wb=Split-Path $lib; $out="$wb\$Folder"; $fig="$(Split-Path $wb)\figures\ansys"; New-Item -ItemType Directory -Force $fig | Out-Null
$p=Get-ChildItem "$out\${Tag}_*.wbpj" | Where-Object Name -match "^$([regex]::Escape($Tag))_\d{6}\.wbpj$" | Sort-Object LastWriteTime | Select-Object -Last 1; if(-not $p){"no project for $Tag"; exit 1}
$lk=($p.FullName -replace "\.wbpj$","_files")+"\.lock"; if(Test-Path -LiteralPath $lk){Remove-Item -LiteralPath $lk -Force -Confirm:$false}
(Get-Content "$lib\$Script" -Raw).Replace('@OUTDIR@',$out).Replace('@TAG@',$Tag).Replace('@FIGS@',$fig) | Out-File "$fig\$Tag.py" -Encoding ascii
$mark="$fig\${Tag}_mark.txt"; $j="$fig\${Tag}.wbjn"
@"
# encoding: utf-8
import traceback
out = open(r"$mark", "w")
try:
    Open(FilePath=r"$($p.FullName)"); s = GetSystem(Name="SYS"); m = s.GetContainer(ComponentName="Model"); m.Edit(Interactive=False)
    m.SendCommand(Language="Python", Command=open(r"$fig\$Tag.py").read()); m.Exit(); out.write("DONE\n")
except Exception:
    out.write(traceback.format_exc() + "FAILED\n")
out.close()
"@ | Out-File $j -Encoding ascii
& "$wb\run_journal.ps1" -Journal $j -Marker $mark -TimeoutS 900 -StallS 900 | Select-Object -First 2; Get-Content "$fig\${Tag}_images.json" -Raw
