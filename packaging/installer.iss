; Inno Setup script for HavenSetup.exe. Used by build.ps1 (needs Inno Setup 6).
; - Installs for the current user only: no administrator rights needed.
; - Installs to %LOCALAPPDATA%\Programs\Haven, with a Start-menu shortcut and an uninstaller.
; - Changes nothing else on the PC. On uninstall it ASKS before deleting private data.

#ifndef AppVersion
  #define AppVersion "0.9.1"
#endif
#define AppName "Haven"

[Setup]
AppId={{6F1C7A52-3B8E-4C1D-9E57-2A4F0B6D8C31}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion} (beta)
AppPublisher=Haven project
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=HavenSetup-{#AppVersion}
SetupIconFile=haven.ico
UninstallDisplayIcon={app}\Haven.exe
UninstallDisplayName={#AppName}
LicenseFile=..\TERMS.md
InfoBeforeFile=READ-ME-FIRST.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Haven installer
VersionInfoProductName={#AppName}
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\Haven\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "READ-ME-FIRST.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; DestName: "THIRD_PARTY_NOTICES.txt"; Flags: ignoreversion
Source: "..\PRIVACY.md"; DestDir: "{app}"; DestName: "PRIVACY.txt"; Flags: ignoreversion
Source: "..\TERMS.md"; DestDir: "{app}"; DestName: "TERMS.txt"; Flags: ignoreversion
Source: "..\SAFETY.md"; DestDir: "{app}"; DestName: "SAFETY.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Haven.exe"
Name: "{autoprograms}\{#AppName} - read me first"; Filename: "{app}\READ-ME-FIRST.txt"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Haven.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Haven.exe"; Description: "Open Haven now"; Flags: nowait postinstall skipifsilent

[Code]
const
  WebView2Key = '\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function HasRuntime(Root: Integer; Path: String): Boolean;
var
  V: String;
begin
  Result := RegQueryStringValue(Root, Path, 'pv', V) and (V <> '') and (V <> '0.0.0.0');
end;

function HasWebView2: Boolean;
begin
  Result := HasRuntime(HKLM, 'SOFTWARE\WOW6432Node' + WebView2Key)
    or HasRuntime(HKLM, 'SOFTWARE' + WebView2Key)
    or HasRuntime(HKCU, 'Software' + WebView2Key);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and not HasWebView2 then
    SuppressibleMsgBox('Haven looks best with Microsoft Edge WebView2, which seems to be missing '
      + 'on this PC (it is built into Windows 11 and most Windows 10 PCs).' + #13#10 + #13#10
      + 'Haven will still work using its simpler classic window. To get the modern look, '
      + 'install the free "WebView2 Runtime" from Microsoft''s website.',
      mbInformation, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\Haven');
    if DirExists(DataDir) then
      if SuppressibleMsgBox('Also delete your private Haven data (your encrypted chats, moods, '
          + 'check-ins and settings)?' + #13#10 + #13#10
          + 'Choose No to keep it, for example if you plan to install Haven again.',
          mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
        DelTree(DataDir, True, True, True);
    DelTree(ExpandConstant('{localappdata}\Haven\logs'), True, True, True);
  end;
end;
