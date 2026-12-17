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
UninstallDisplayName=Deep-Risk
UninstallDisplayIcon={app}\DeepRiskManager.exe
OutputDir=dist
OutputBaseFilename=Deep-Risk-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
DisableProgramGroupPage=yes
CloseApplications=yes
CloseApplicationsFilter=DeepRiskManager.exe,DeepRiskDashboard.exe
RestartApplications=no
SetupLogging=yes

[Files]
Source: "dist\DeepRiskManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\DeepRiskDashboard\*"; DestDir: "{app}\DeepRiskDashboard"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Deep-Risk Control Center"; Filename: "{app}\DeepRiskManager.exe"
Name: "{autodesktop}\Deep-Risk"; Filename: "{app}\DeepRiskManager.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Run]
Filename: "{app}\DeepRiskManager.exe"; Description: "Open the Deep-Risk control center"; Flags: postinstall nowait skipifsilent

[Code]
procedure StopDeepRiskProcesses();
var
  ResultCode: Integer;
begin
  { Close only the dedicated cockpit browser profile, preserving normal browser windows. }
  Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "$p=Join-Path $env:APPDATA ''DeepRisk\CockpitBrowserProfile''; Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($p,[StringComparison]::OrdinalIgnoreCase) -ge 0 } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM DeepRiskManager.exe /T /F',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM DeepRiskDashboard.exe /T /F',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(750);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopDeepRiskProcesses();
  Result := '';
end;

function InitializeUninstall(): Boolean;
begin
  Result := True;
  if MsgBox('Your Deep-Risk settings, API keys, account data, and logs are kept when the app is removed. Continue uninstalling?', mbConfirmation, MB_YESNO) = IDNO then
    Result := False
  else
    StopDeepRiskProcesses();
end;
