# Launch a journal; return as soon as its marker says DONE or FAILED, or when it stops making progress.
# On a stall, list every process started since launch with its window title. Closes only this call's process tree.
param([string]$Journal,[string]$Marker,[int]$TimeoutS=110,[int]$StallS=40,[string]$Style='Minimized',[switch]$NoBatch)
Add-Type @"
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public class WinList{
 delegate bool CB(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(CB c,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr p,CB c,IntPtr l);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder s,int n);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 static string T(IntPtr h){var s=new StringBuilder(400);GetWindowText(h,s,400);return s.ToString();}
 static string C(IntPtr h){var s=new StringBuilder(200);GetClassName(h,s,200);return s.ToString();}
 public static List<string> For(uint pid){var o=new List<string>();EnumWindows((h,l)=>{uint q;GetWindowThreadProcessId(h,out q);if(q==pid){var t=T(h);var c=C(h);if(t!=""||c=="#32770"){o.Add("  window vis="+IsWindowVisible(h)+" class="+c+" title="+t);if(c=="#32770")EnumChildWindows(h,(k,m)=>{var x=T(k);if(x!="")o.Add("     text: "+x);return true;},IntPtr.Zero);}}return true;},IntPtr.Zero);return o;}
}
"@
if(Test-Path -LiteralPath $Marker){Remove-Item -LiteralPath $Marker -Confirm:$false}
$t0=Get-Date; $sw=[Diagnostics.Stopwatch]::StartNew(); $state='TIMEOUT'; $size=-1; $last=0; $low=$null; $gone=$null; $minFree=1e9; $os=New-Object System.Diagnostics.PerformanceCounter("Memory","Available MBytes")
$pr=Start-Process 'C:\Program Files\ANSYS Inc\v261\Framework\bin\win64\runwb2.exe' -ArgumentList (@(if(-not $NoBatch){'-B'})+@('-R',"`"$Journal`"")) -PassThru -WindowStyle $Style
while($sw.Elapsed.TotalSeconds -lt $TimeoutS){
  Start-Sleep -Milliseconds 500
  $fm=$os.NextValue(); if($fm -lt $minFree){$minFree=$fm}
  if($fm -lt 500){ if($null -eq $low){$low=$sw.Elapsed.TotalSeconds}; if($sw.Elapsed.TotalSeconds-$low -gt 15){$state='LOWMEM';break} } else {$low=$null}
  if(Test-Path -LiteralPath $Marker){
    $n=(Get-Item -LiteralPath $Marker).Length
    if($n -ne $size){$size=$n;$last=$sw.Elapsed.TotalSeconds}
    $l=Get-Content -LiteralPath $Marker -Tail 1 -ErrorAction SilentlyContinue
    if($l -match '^(DONE|FAILED)\s*$'){$state=$Matches[1];break}
    if($sw.Elapsed.TotalSeconds-$last -gt $StallS){$state='STALLED';break}
  }
  # Workbench has ended without an end mark: allow 30 s for the mark to appear, then stop waiting
  if($pr.HasExited){ if($null -eq $gone){$gone=$sw.Elapsed.TotalSeconds}; if($sw.Elapsed.TotalSeconds-$gone -gt 30){$state='WORKBENCH GONE';break} }
}
"state=$state t=$([int]$sw.Elapsed.TotalSeconds)s min_free_MB=$([int]$minFree)"
if(Test-Path -LiteralPath $Marker){Get-Content -LiteralPath $Marker}
function Get-Descendant($id){ Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" | ForEach-Object { Get-Descendant $_.ProcessId; $_.ProcessId } }
if($state -in 'STALLED','TIMEOUT'){
  '--- processes started since launch'
  Get-Process | Where-Object { try{$_.StartTime -ge $t0}catch{$false} } | Select-Object Id,ProcessName,@{n='CPUs';e={[math]::Round($_.CPU,1)}},@{n='MB';e={[int]($_.WorkingSet64/1MB)}},MainWindowTitle | Format-Table -AutoSize | Out-String
  Get-Process | Where-Object { try{$_.StartTime -ge $t0}catch{$false} } | ForEach-Object { $w=[WinList]::For($_.Id); if($w.Count){ "[$($_.ProcessName) $($_.Id)]"; $w } }
} else { $null=$pr.WaitForExit(20000) }
foreach($id in @(Get-Descendant $pr.Id)+$pr.Id){ Stop-Process -Id $id -Force -Confirm:$false -ErrorAction SilentlyContinue }
exit 0




