; MoteDeck 萬能安裝檔（救援/恢復用途）。
; 與正常安裝檔 MoteDeckSetup.iss 的區別：
;   - 不做舊版備份/恢復、不做啟動驗證、不做系統管理員帳號檢查、
;     不因舊處理程序未結束或上次安裝殘留而中止；
;   - 安裝前先請求舊處理程序正常結束（沿用 stop-app.ps1 的結束契約），
;     隨後按精確檔案名強制結束殘留處理程序（不含通配舊版主程式時
;     會先確認安裝器自身檔案名不會命中）；
;   - 直接覆蓋安裝，並清掉上次安裝留下的升級殘留
;     （.installing-previous 備份資料夾等，即用戶卡在
;     "無法恢復上次安裝保留的舊版" 提示的根源）。
; 代價：正在執行的 MoteDeck 會被結束，未儲存的介面狀態丟失；
; 覆蓋安裝失敗時沒有舊版可回滾，重跑一次本安裝檔即可。

#define AppName "MoteDeck"
#define AppPublisher "MoteDeck项目"
#define VersionFileHandle FileOpen(AddBackslash(SourcePath) + "..\src\motedeck\VERSION")
#if !VersionFileHandle
  #error "Cannot read src\motedeck\VERSION"
#endif
#define AppVersion Trim(FileRead(VersionFileHandle))
#expr FileClose(VersionFileHandle)
; 主程式檔案名固定為 MoteDeck.exe，與正常安裝檔一致（含相同 AppId），
; 升級/救援互相覆蓋時 Windows 系統匣圖示位置不會丟失。
#define AppExeName AppName + ".exe"
#define AppFolder "MoteDeck"
#define DistDir "..\dist\MoteDeck"

[Setup]
AppId={{B6E8B6F0-7B9B-4B7C-9E7E-3B7B2C6B0F5C}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\MoteDeck
DefaultGroupName=MoteDeck
UsePreviousGroup=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
SetupIconFile=..\src\motedeck\assets\icons\remote-mic.ico
WizardSmallImageFile=wizard-small.png
OutputBaseFilename=MoteDeckSetup-{#AppVersion}-universal
OutputDir=..\dist\installer
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExeName}
CloseApplications=no
RestartApplications=no

[Languages]
; 繁體中文（台灣）優先，並保留簡體中文語言選項。
Name: "chinesetrad"; MessagesFile: "ChineseTraditional.isl"
Name: "chinesesimp"; MessagesFile: "ChineseSimplified.isl"

[CustomMessages]
chinesetrad.CreateDesktopIcon=建立桌面捷徑
chinesesimp.CreateDesktopIcon=创建桌面快捷方式
chinesetrad.AdditionalTasks=附加工作:
chinesesimp.AdditionalTasks=附加任务:
chinesetrad.StopApp=停止
chinesesimp.StopApp=停止
chinesetrad.UninstallApp=解除安裝
chinesesimp.UninstallApp=卸载
chinesetrad.LaunchApp=立即執行
chinesesimp.LaunchApp=立即运行

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\..\..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; DestName: "THIRD_PARTY_NOTICES.md"; Flags: ignoreversion
Source: "..\..\..\..\THIRD_PARTY_SOURCE.md"; DestDir: "{app}"; DestName: "THIRD_PARTY_SOURCE.md"; Flags: ignoreversion
Source: "..\..\..\..\THIRD_PARTY_LICENSES\*"; DestDir: "{app}\THIRD_PARTY_LICENSES"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\..\..\..\LICENSE.md"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\..\..\..\COPYRIGHT.md"; DestDir: "{app}"; DestName: "COPYRIGHT.txt"; Flags: ignoreversion
Source: "..\ATTRIBUTION.md"; DestDir: "{app}"; DestName: "ATTRIBUTION.txt"; Flags: ignoreversion
; stop-app.ps1 與結束契約標記與正常安裝檔保持一致：
; 解除安裝流程和"停止"捷徑依賴 {app}\stop-app.ps1 常駐。
Source: "stop-app.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "stop-app.ps1"; DestDir: "{tmp}"; Flags: dontcopy
Source: "application-exit-contract-v1.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\src\motedeck\assets\icons\remote-mic.ico"; DestDir: "{app}"; DestName: "MoteDeck.ico"; Flags: ignoreversion

[InstallDelete]
; 萬能包不做備份，直接清掉上次安裝留下的全部升級殘留
; （含正常安裝檔用於自救的備份資料夾），不再有可恢復對象。
Type: filesandordirs; Name: "{app}\.installing-previous"
Type: files; Name: "{app}\.installing-previous.state"
Type: files; Name: "{app}\{#AppExeName}.installing-previous"
; 主程式檔案名固定化之前遺留的帶版本號碼舊主程式，升級時統一清理。
Type: files; Name: "{app}\MoteDeck *.exe"
Type: files; Name: "{app}\MoteDeck *.exe.installing-previous"
Type: files; Name: "{app}\MiOpention* *.exe"
Type: files; Name: "{app}\RemoteMicRC003.exe"

[UninstallDelete]
; 解除安裝時保底清理升級殘留。
Type: filesandordirs; Name: "{app}\.installing-previous"
Type: files; Name: "{app}\.installing-previous.state"
Type: files; Name: "{app}\{#AppExeName}.installing-previous"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalTasks}"
; 與正常安裝檔一致：不提供"開機自動啟動"任務，由應用程式內選項控制。

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\MoteDeck.ico"
Name: "{group}\{cm:StopApp} {#AppName}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\stop-app.ps1"" -AppPath ""{app}"" -ConfigRoot ""{localappdata}\{#AppFolder}"""; WorkingDir: "{app}"; Flags: runminimized
Name: "{group}\{cm:UninstallApp} {#AppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\MoteDeck.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Parameters: "--settings"; Description: "{cm:LaunchApp} {#AppName}"; Flags: postinstall nowait skipifsilent

[Code]
const
  ForceKillDelayMilliseconds = 500;

procedure RemoveOwnedLoginStartupValue;
var
  AppExecutable: String;
  CurrentCommand: String;
  ExpectedCommand: String;
  ExpectedQuotedCommand: String;
begin
  if not RegQueryStringValue(
    HKCU,
    'Software\Microsoft\Windows\CurrentVersion\Run',
    'RemoteMicRC003',
    CurrentCommand
  ) then
    exit;

  AppExecutable := ExpandConstant('{app}\{#AppExeName}');
  ExpectedCommand := AppExecutable + ' --background';
  ExpectedQuotedCommand := '"' + AppExecutable + '" --background';
  CurrentCommand := Trim(CurrentCommand);
  if (CompareText(CurrentCommand, ExpectedCommand) = 0) or
     (CompareText(CurrentCommand, ExpectedQuotedCommand) = 0) then
    RegDeleteValue(
      HKCU,
      'Software\Microsoft\Windows\CurrentVersion\Run',
      'RemoteMicRC003'
    );
end;

{ 请求旧进程按退出契约正常退出；不检查退出码，万能包不因此中止。 }
procedure RunStopScriptBestEffort(const ScriptPath: String);
var
  Parameters: String;
  PowerShellPath: String;
  ResultCode: Integer;
begin
  if not FileExists(ScriptPath) then
    exit;
  PowerShellPath := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
  Parameters :=
    '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' +
    ScriptPath + '" -AppPath "' + ExpandConstant('{app}') +
    '" -ConfigRoot "' +
    ExpandConstant('{localappdata}\{#AppFolder}') + '"';
  Exec(
    PowerShellPath,
    Parameters,
    ExpandConstant('{app}'),
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

procedure KillImage(const ImageName, OwnImageName: String);
var
  ResultCode: Integer;
begin
  if CompareText(OwnImageName, ImageName) = 0 then
    exit;
  Exec(
    ExpandConstant('{sys}\taskkill.exe'),
    '/F /IM "' + ImageName + '"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

{ 兜底强制结束残留进程。全部使用精确映像名（或不会命中安装器自身
  文件名的模式），且跳过与安装器自身同名的匹配，避免自杀。 }
procedure ForceKillApplicationProcesses;
var
  OwnImageName: String;
begin
  OwnImageName := LowerCase(ExtractFileName(ExpandConstant('{srcexe}')));
  KillImage('{#AppExeName}', OwnImageName);
  KillImage('MoteDeckHidHelper.exe', OwnImageName);
  KillImage('RemoteMicRC003.exe', OwnImageName);
  KillImage('RemoteMicRC003HidHelper.exe', OwnImageName);
  { 带版本号的旧主程序（如 "MoteDeck 0.2.2.exe"）：模式带空格，
    命中要求文件名以 "MoteDeck " 开头；安装器文件名无空格。 }
  if Pos('motedeck ', OwnImageName) <> 1 then
    KillImage('MoteDeck *.exe', OwnImageName);
  if Pos('miopention', OwnImageName) <> 1 then
    KillImage('MiOpention*.exe', OwnImageName);
  Sleep(ForceKillDelayMilliseconds);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  ExtractTemporaryFile('stop-app.ps1');
  RunStopScriptBestEffort(ExpandConstant('{tmp}\stop-app.ps1'));
  ForceKillApplicationProcesses;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  { 管理员按键组件尽力启用，失败不提示：可稍后在程序内“修复权限”重试。 }
  Exec(
    ExpandConstant('{app}\{#AppExeName}'),
    '--install-hid-helper',
    ExpandConstant('{app}'),
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  RunStopScriptBestEffort(ExpandConstant('{app}\stop-app.ps1'));
  ForceKillApplicationProcesses;
  if FileExists(ExpandConstant('{app}\{#AppExeName}')) then
    Exec(
      ExpandConstant('{app}\{#AppExeName}'),
      '--uninstall-hid-helper',
      ExpandConstant('{app}'),
      SW_HIDE,
      ewWaitUntilTerminated,
      ResultCode
    );
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RemoveOwnedLoginStartupValue;
end;
