# Hilfe fuer test-echt.py und test-github.py: fuehrt eine Aktion mit einem DirToy-Programm aus (Zeitplan, Lauf, Update, Prozesse).
param([string]$Ps1, [string]$Akt, [string]$Nm, [string]$Arg1)
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$xAkt = $Akt; $xNm = $Nm; $xArg = $Arg1
if ($xAkt -eq 'weg') {   # nur eigene Testaufgaben
    if ($xNm -notlike 'DirToy-Test-*') { exit 9 }
    Get-ScheduledTask -TaskPath '\DirToy\' -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -like "DirToy - $xNm*" } | Unregister-ScheduledTask -Confirm:$false
    @(Get-ScheduledTask -TaskPath '\DirToy\' -ErrorAction SilentlyContinue).Count
    exit 0
}
if ($xAkt -eq 'liste') { Get-ScheduledTask | ForEach-Object { $_.TaskPath + $_.TaskName } | Sort-Object; exit 0 }
if ($xAkt -eq 'xml') { Export-ScheduledTask -TaskPath '\DirToy\' -TaskName "DirToy - $xNm"; exit 0 }
if ($xAkt -eq 'start') { Start-ScheduledTask -TaskPath '\DirToy\' -TaskName "DirToy - $xNm"; exit 0 }
if ($xAkt -eq 'info') { $i = Get-ScheduledTask -TaskPath '\DirToy\' -TaskName "DirToy - $xNm" | Get-ScheduledTaskInfo; $s = (Get-ScheduledTask -TaskPath '\DirToy\' -TaskName "DirToy - $xNm").State; "$s|$($i.LastTaskResult)|$($i.LastRunTime)|$($i.NextRunTime)"; exit 0 }
if ($xAkt -eq 'proz') { Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like "*$xArg*" -and $_.CommandLine -notlike '*echt.ps1*' } | ForEach-Object { $_.ProcessId }; exit 0 }
. $Ps1 -NoGui
$ErrorActionPreference = 'Stop'
Load-Tasks
$s = @{ Type = 0; Time = '00:00'; Days = @('Monday'); Minutes = 30; Start2 = $false; Repeat = $false; RepMinutes = 60; RepHours = 10; Notify = 0 }
try {
    switch ($xAkt) {
        'neu' { $t = New-Task $xNm; $p = $xArg -split '\|'; $t.A = $p[0]; $t.B = $p[1]; $s.Time = $p[2]; $script:tasks = @($t); Register-Sched $t ([pscustomobject]$s); Save-Tasks; $t.Id }
        'typ' { $t = $script:tasks[0]; $p = $xArg -split '\|'; $s.Type = [int]$p[0]; $s.Time = $p[1]; $s.Days = @('Monday', 'Wednesday'); $s.Minutes = 15; $s.Repeat = [bool][int]$p[2]
            Register-Sched $t ([pscustomobject]$s); Save-Tasks
            $st = Get-ScheduledTask -TaskPath '\DirToy\' -TaskName $t.SchedName; $tr = @($st.Triggers)[0]
            "$($tr.CimClass.CimClassName)|$($tr.StartBoundary)|$($tr.DaysOfWeek)|$($tr.Repetition.Interval)|$($tr.Repetition.Duration)|$($st.Settings.StartWhenAvailable)|$((Get-SchedInfo $t).Next)" }
        'name' { $t = $script:tasks[0]; $t.Name = $xArg; Register-Sched $t $t.Schedule; Save-Tasks; $t.SchedName }
        'ende' { $t = $script:tasks[0]; Unregister-Sched $t; Save-Tasks; [string]($null -eq (Get-SchedInfo $t)) }
        'lauf' { $script:headless = $true; $r = Run-Task $script:tasks[0] $false; "$($r.Errors)|$($r.Copied)|$($r.Deleted)" }
        'inst' { $p = $xArg -split '\|'; Install-Update ([pscustomobject]@{ Version = [version]$p[0]; Tag = "v$($p[0])" }) $script:scriptPath $p[1]; 'installiert' }
    }
} catch { "FEHLER: $($_.Exception.Message)" }
exit 0
