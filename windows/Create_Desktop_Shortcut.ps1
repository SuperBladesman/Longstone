# Creates a desktop (and Start menu) shortcut to Longstone.exe in this folder.
$exe = Join-Path $PSScriptRoot 'Longstone.exe'
if (-not (Test-Path $exe)) { Write-Host "Longstone.exe not found next to this script."; exit 1 }
$shell = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath('Desktop'), (Join-Path ([Environment]::GetFolderPath('Programs')) ''))) {
    $lnk = $shell.CreateShortcut((Join-Path $dir 'Longstone.lnk'))
    $lnk.TargetPath = $exe
    $lnk.WorkingDirectory = [Environment]::GetFolderPath('MyDocuments')
    $lnk.IconLocation = "$exe,0"
    $lnk.Description = 'Longstone - XRD crystallite size and strain analysis'
    $lnk.Save()
    Write-Host "Shortcut created in $dir"
}
