# Runs the jobs listed in workbench\queue.txt, one at a time, reading the list again before each job so jobs can be added or moved while it runs.
# A line is "REREAD", "DENTED <id>", "VALIDATION <id>" or "PROD <mesh> <id>". Done lines are moved to queue_done.txt. Write STOP as the first line to end after the current job.
param([double]$MinGB=2.5)
$l=$PSScriptRoot; $w=Split-Path $l; $v="$w\validation"; $q="$w\queue.txt"; $dn="$w\queue_done.txt"
Add-Type -Name P -Namespace K -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint e);'
[void][K.P]::SetThreadExecutionState([uint32]'0x80000001')
while($true){
  $j=@(Get-Content -LiteralPath $q | Where-Object {$_.Trim()}); if(-not $j.Count){'QUEUE EMPTY'; break}
  $job=$j[0].Trim(); if($job -eq 'STOP'){'QUEUE STOPPED'; break}
  $n=0; while(@(Get-Process ANSYS,AnsysWBU,AnsysFW -ErrorAction SilentlyContinue).Count -and $n -lt 240){Start-Sleep 1;$n++}
  if($n -ge 240){"another Ansys session is still open, $job not started"; exit 4}
  $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB; "{0:HH:mm:ss} START {1} ({2:n1} GB free)" -f (Get-Date),$job,$free
  if($free -lt $MinGB){"too little memory, $job not started"; exit 3}
  $a=$job -split '\s+'
  switch($a[0]){
    'REREAD' { $p=Start-Process "C:\Program Files\ANSYS Inc\v261\Framework\bin\win64\RunWB2.exe" -ArgumentList '-B','-R',"`"$v\MAT_Bx_reread.wbjn`"" -PassThru -WindowStyle Hidden; if(-not $p.WaitForExit(1800000)){"re-read passed 30 min"; exit 5} }
    'DENTED' { & "$l\run_dented.ps1" -Ids $a[1] }
    'VALIDATION' { & "$l\run_validation.ps1" -Ids $a[1] -TimeoutS 7200 }
    'PROD' { & "$l\run_prod.ps1" -Mesh $a[1] -Ids $a[2] }
    'CFG' { & "$l\run_dent.ps1" -Cfg "$w\production\$($a[1])_cfg.json" -Script cont_mech_next.py | Out-File "$w\production\$($a[1])_run.txt" -Encoding utf8 }
    'IMAGES' { & "$l\run_images.ps1" -Folder $a[1] -Tag $a[2] }
    default { "unknown job: $job"; exit 6 }
  }
  "{0:HH:mm:ss} END {1}" -f (Get-Date),$job
  $now=@(Get-Content -LiteralPath $q | Where-Object {$_.Trim()}); $i=[array]::IndexOf(@($now | ForEach-Object {$_.Trim()}),$job)
  $rest=@(for($k=0;$k -lt $now.Count;$k++){ if($k -ne $i){$now[$k]} }); Set-Content -LiteralPath $q -Value $rest -Encoding ascii
  Add-Content -LiteralPath $dn -Value ("{0:yyyy-MM-dd HH:mm} {1}" -f (Get-Date),$job) -Encoding ascii
}
