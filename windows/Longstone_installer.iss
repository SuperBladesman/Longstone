; Inno Setup script for Longstone (https://jrsoftware.org/isinfo.php, free).
; Produces a single Longstone_1.0.0_Setup.exe that installs per user (no admin
; rights needed), adds desktop and Start menu shortcuts and an uninstaller.
; build_windows.bat compiles this automatically if Inno Setup 6 is installed.
#define AppVer "1.0.0"
#ifndef DistDir
  #define DistDir "..\dist\Longstone"
#endif

[Setup]
; Not the AppId Völva had, so an installed Völva stays, with its own uninstaller, until it is removed.
AppId={{B4E0A6D2-93C5-4F7B-A1D8-2C6E7F50913A}
AppName=Longstone
AppVersion={#AppVer}
AppVerName=Longstone {#AppVer}
AppPublisher=University of Sheffield
DefaultDirName={localappdata}\Programs\Longstone
DefaultGroupName=Longstone
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputBaseFilename=Longstone_{#AppVer}_Setup
OutputDir=.
SetupIconFile=..\longstone\gui\longstone.ico
UninstallDisplayIcon={app}\Longstone.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Longstone {#AppVer}"; Filename: "{app}\Longstone.exe"; WorkingDir: "{userdocs}"
Name: "{userdesktop}\Longstone {#AppVer}"; Filename: "{app}\Longstone.exe"; WorkingDir: "{userdocs}"; Tasks: desktopicon

[Run]
Filename: "{app}\Longstone.exe"; Description: "Start Longstone now"; Flags: nowait postinstall skipifsilent
