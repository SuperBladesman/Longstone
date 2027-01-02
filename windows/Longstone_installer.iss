; Inno Setup script for Longstone (https://jrsoftware.org/isinfo.php, free).
; Produces a single Longstone_1.0.0_Setup.exe that installs per user (no admin
; rights needed), adds desktop and Start menu shortcuts and an uninstaller.
; build_windows.bat compiles this automatically if Inno Setup 6 is installed.
#define AppVer "1.0.0"
; the taskbar identity, as the application sets it (TASKBAR_ID in longstone/gui/app.py)
#define TaskbarId "Sheffield.Longstone.1"
#ifndef DistDir
  #define DistDir "..\dist\Longstone"
#endif

[Setup]
; Not the AppId Völva had, so an installed Völva stays, with its own uninstaller, until it is removed.
AppId={{B4E0A6D2-93C5-4F7B-A1D8-2C6E7F50913A}
AppName=Longstone
AppVersion={#AppVer}
AppVerName=Longstone {#AppVer}
AppPublisher=Nik Reeves-McLaren
AppPublisherURL=https://github.com/SuperBladesman/Longstone
AppSupportURL=https://github.com/SuperBladesman/Longstone/issues
AppUpdatesURL=https://github.com/SuperBladesman/Longstone/releases
; Longstone holds this while it is open (longstone/gui/app.py), so files in use are never replaced.
AppMutex=LongstoneIsRunning
; Never close Longstone on the user's behalf: a window may hold results not yet exported.
CloseApplications=no
; 64-bit only, as Python and Qt are.
ArchitecturesAllowed=x64compatible
VersionInfoVersion={#AppVer}
DefaultDirName={localappdata}\Programs\Longstone
DefaultGroupName=Longstone
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputBaseFilename=Longstone_{#AppVer}_Setup
OutputDir=.
SetupIconFile=..\longstone\gui\longstone.ico
UninstallDisplayIcon={app}\Longstone.exe
; Nothing is associated: this makes Windows refresh its icons once the files are in place.
ChangesAssociations=yes
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[InstallDelete]
; the libraries of the version being replaced; nothing of the user's is kept here
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Excludes: "\_internal\examples"; Flags: recursesubdirs ignoreversion
; the examples go beside the application, where an update adds to the folder and never empties it
Source: "{#DistDir}\_internal\examples\*"; DestDir: "{app}\examples"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Longstone"; Filename: "{app}\Longstone.exe"; WorkingDir: "{userdocs}"; AppUserModelID: "{#TaskbarId}"
Name: "{userdesktop}\Longstone"; Filename: "{app}\Longstone.exe"; WorkingDir: "{userdocs}"; AppUserModelID: "{#TaskbarId}"; Tasks: desktopicon

[Run]
Filename: "{app}\Longstone.exe"; Description: "Start Longstone now"; Flags: nowait postinstall skipifsilent
; Longstone's own Update button runs this installer with /SILENT /RELAUNCH=1.
Filename: "{app}\Longstone.exe"; Flags: nowait; Check: Relaunch

[Code]
// The Update button starts this installer as Longstone closes: give it time to finish.
function InitializeSetup: Boolean;
var
  I: Integer;
begin
  if ExpandConstant('{param:RELAUNCH|0}') = '1' then
    for I := 1 to 150 do
      if CheckForMutexes('LongstoneIsRunning') then Sleep(200) else break;
  Result := True;
end;

function Relaunch: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:RELAUNCH|0}') = '1');
end;
