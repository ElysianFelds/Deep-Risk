; Inno Setup installer definition. Build output comes from scripts/build_windows.ps1.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{E589D992-DB53-4E2E-B034-6B88F895850A}
AppName=Deep-Risk
AppVersion={#AppVersion}
AppPublisher=ElysianFelds
DefaultDirName={autopf}\Deep-Risk
DefaultGroupName=Deep-Risk
UninstallDisplayIcon={app}\DeepRisk.exe
OutputDir=dist
OutputBaseFilename=Deep-Risk-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no

[Files]
Source: "dist\DeepRisk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Deep-Risk"; Filename: "{app}\DeepRisk.exe"
Name: "{autodesktop}\Deep-Risk"; Filename: "{app}\DeepRisk.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Run]
Filename: "{app}\DeepRisk.exe"; Description: "Launch Deep-Risk"; Flags: postinstall nowait skipifsilent

[Code]
function InitializeUninstall(): Boolean;
begin
  Result := True;
  if MsgBox('Your Deep-Risk settings, API keys, account data, and logs are kept when the app is removed. Continue uninstalling?', mbConfirmation, MB_YESNO) = IDNO then
    Result := False;
end;
