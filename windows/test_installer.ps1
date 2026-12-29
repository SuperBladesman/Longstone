# Installs out\Longstone_*_Setup.exe, uses the application, updates over it and uninstalls it.
# Run on GitHub by .github\workflows\installer.yml; it installs into this account's own program folder.
$ErrorActionPreference = 'Stop'
$setup = (Get-Item out\Longstone_*_Setup.exe).FullName
$version = [regex]::Match($setup, 'Longstone_([\d.]+)_Setup').Groups[1].Value
$app = Join-Path $env:LOCALAPPDATA 'Programs\Longstone'
$exe = Join-Path $app 'Longstone.exe'
$desktop = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Longstone.lnk'
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Longstone\Longstone.lnk'

function Check($ok, $what) { if (-not $ok) { throw "FAILED: $what" }; Write-Host "ok: $what" }
function RunSetup($more) {
    $p = Start-Process $setup -ArgumentList (@('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') + $more) -PassThru -Wait
    return $p.ExitCode
}
function WaitForWindow($seconds) {
    for ($i = 0; $i -lt $seconds; $i++) {
        $p = Get-Process Longstone -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "Longstone ${version}:*" } | Select-Object -First 1
        if ($p) { return $p }
        Start-Sleep 1
    }
    return $null
}
function CloseLongstone($p) {
    [void]$p.CloseMainWindow()
    if (-not $p.WaitForExit(30000)) { throw 'FAILED: Longstone did not close' }
}

Write-Host '--- install'
Check ((RunSetup '/TASKS=desktopicon') -eq 0) 'installed without administrator rights'
Check (Test-Path $exe) 'the application is in the user''s own program folder'
Check (Test-Path $desktop) 'desktop shortcut'
Check (Test-Path $menu) 'Start menu shortcut'
Check (Test-Path "$app\_internal\licences\READ ME.txt") 'licences included'

Write-Host '--- analyse a pattern with the installed application'
$ex = "$app\_internal\examples"
$p = Start-Process $exe -ArgumentList 'analyse', "`"$ex\SYNTHETIC_CeO2_Lvol34nm.xy`"", '--profile', "`"$ex\SYNTHETIC_LaB6_profile.json`"", '-o', "`"$PWD\installed_results`"" -PassThru -Wait
Check ($p.ExitCode -eq 0) 'the analysis ran'
Check ((Get-Content installed_results\SYNTHETIC_CeO2_Lvol34nm_report.txt -Raw -Encoding utf8) -match '34\.0 ± 0\.3 nm') 'the size is 34.0 ± 0.3 nm'

Write-Host '--- start it as a user would, and try to install over it while it is open'
Start-Process $desktop
$p = WaitForWindow 90
Check ($null -ne $p) 'the window opened from the desktop shortcut'
Check ((RunSetup @()) -ne 0) 'the installer refuses while Longstone is open'
Check (-not $p.HasExited) 'and leaves it open'
CloseLongstone $p

Write-Host '--- update, as the Update button does'
New-Item "$app\_internal\left_over_from_before.txt" -ItemType File | Out-Null
$before = Get-Date
python -c "import sys; from longstone import updates; updates.start_installer(sys.argv[1])" $setup
if ($LASTEXITCODE) { throw 'FAILED: start_installer' }
$p = WaitForWindow 180
Check ($null -ne $p) 'the new version started by itself'
Check ($p.StartTime -gt $before) 'and is a new process'
Check (-not (Test-Path "$app\_internal\left_over_from_before.txt")) 'the old libraries were removed'
Check (Test-Path $desktop) 'the desktop shortcut was kept'
Check (@(Get-ChildItem (Split-Path $menu)).Count -eq 1) 'one Start menu entry, not two'
CloseLongstone $p

Write-Host '--- the installed application knows how it was installed, and asks GitHub'
$p = Start-Process $exe -ArgumentList 'check-updates', "$PWD\update_check.txt" -PassThru -Wait
Get-Content update_check.txt
Check ($p.ExitCode -eq 0) 'GitHub answered the installed application'
Check ((Get-Content update_check.txt -Raw) -match 'installed as: installer') 'it takes the Update button'

Write-Host '--- uninstall'
Start-Process "$app\unins000.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait
for ($i = 0; $i -lt 30 -and (Test-Path $exe); $i++) { Start-Sleep 1 }
Check (-not (Test-Path $exe)) 'the application is gone'
Check (-not (Test-Path $desktop)) 'the desktop shortcut is gone'
Check (-not (Test-Path $menu)) 'the Start menu entry is gone'
Write-Host 'All installer checks passed.'
