; Inno Setup Script for Utanium Icon Helper
; ==========================================
;
; Prerequisites:
;   1. Download and install Inno Setup from: https://jrsoftware.org/isdl.php
;   2. Build the app first: pyinstaller UtaniumIconHelper.spec
;   3. Open this file in Inno Setup Compiler and click Build > Compile
;
; Output: Output/UtaniumIconHelper_Setup.exe

#define MyAppName "Utanium Icon Helper"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "Utanium"
#define MyAppURL "https://github.com/IbrahimElmourchidi/utanium_icon_helper"
#define MyAppExeName "UtaniumIconHelper.exe"

[Setup]
; App identity
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Installation settings
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; Output settings
OutputDir=Output
OutputBaseFilename=UtaniumIconHelper_Setup_{#MyAppVersion}
SetupIconFile=
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes

; Windows settings
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
WizardStyle=modern
WizardSizePercent=100

; Uninstall settings
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Include all files from the PyInstaller dist folder
Source: "dist\UtaniumIconHelper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start Menu shortcut
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
; Desktop shortcut (optional, based on user choice)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Option to launch app after installation
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
// Custom code to handle profile migration if needed
procedure CurStepChanged(CurStep: TSetupStep);
var
  ProfilesDir: String;
begin
  if CurStep = ssPostInstall then
  begin
    // Create profiles directory in app folder
    ProfilesDir := ExpandConstant('{app}\profiles');
    if not DirExists(ProfilesDir) then
      CreateDir(ProfilesDir);
  end;
end;
