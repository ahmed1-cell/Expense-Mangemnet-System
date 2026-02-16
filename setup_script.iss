; Script generated for Arrians Expense Manager

#define MyAppName "Arrians Expense Manager"
#define MyAppVersion "1.0"
#define MyAppPublisher "Muhammad Ahmed"
#define MyAppExeName "app.exe"

[Setup]
; NOTE: The value of AppId uniquely identifies this application.
; Do not use the same AppId value in installers for other applications.
AppId= {{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright=Created by Muhammad Ahmed
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
; Save the installer file here
OutputDir=d:\Arrians - Expense Management System\Installer_Output
OutputBaseFilename=Arrians_Expense_Manager_Setup_v1.0
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; The source file is your compiled EXE from PyInstaller
Source: "d:\Arrians - Expense Management System\dist\app.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Creates shortcuts in Start Menu and Desktop
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Option to run the app immediately after installation finishes
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent