# One solid check run with a memory check; keeps Windows awake while it runs.
param([string]$Tag,[int]$TimeoutS=3600,[string]$Reuse="")
Add-Type -Name P -Namespace K -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint e);'
[void][K.P]::SetThreadExecutionState([uint32]'0x80000001')
$free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
if($free -lt 4){"only {0:n1} GB free, not started" -f $free; 'SOLID RUN ENDED'; exit 3}
& "$PSScriptRoot\run_solid.ps1" -Cfg "$(Split-Path $PSScriptRoot)\solid\${Tag}_cfg.json" -TimeoutS $TimeoutS -Reuse $Reuse | Select-Object -First 12
'SOLID RUN ENDED'
