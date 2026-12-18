#define MyAppVersion GetVersionNumbersString("..\main.dist\AutoHibernate.exe")

[Setup]
; NOTE: The value of AppId uniquely identifies this application. Do not use the same AppId value in installers for other applications.
; (To generate a new GUID, click Tools | Generate GUID inside the IDE.)
AppId={{FF45D58B-D366-4398-A441-C6F5CFE6B15F}
AppName=AutoHibernate
AppVersion={#MyAppVersion}
;AppVerName={cm:NameAndVersion,AutoHibernate,{#MyAppVersion}}
AppPublisher=Nieznany237
AppPublisherURL=https://github.com/Nieznany237/AutoHibernate
AppSupportURL=https://github.com/Nieznany237/AutoHibernate
AppUpdatesURL=https://github.com/Nieznany237/AutoHibernate
DefaultDirName={autopf}\AutoHibernate
UninstallDisplayIcon={app}\AutoHibernate.exe
; "ArchitecturesAllowed=x64compatible" specifies that Setup cannot run on anything but x64 and Windows 11 on Arm.
ArchitecturesAllowed=x64compatible
; "ArchitecturesInstallIn64BitMode=x64compatible" requests that the install be done in "64-bit mode" on x64 or Windows 11 on Arm.
; This means it should use the native 64-bit Program Files directory and the 64-bit view of the registry.
ArchitecturesInstallIn64BitMode=x64compatible
; Uncomment the following line to use a 64-bit installer.
;SetupArchitecture=x64
DefaultGroupName=AutoHibernate
AllowNoIcons=yes
LicenseFile=..\LICENSE
; Remove the following line to run in administrative install mode (install for all users).
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=.
OutputBaseFilename=AutoHibernate-Setup-{#MyAppVersion}
SetupIconFile=..\icon.ico
SolidCompression=yes
WizardStyle=modern

VersionInfoVersion={#MyAppVersion}
VersionInfoCompany=Nieznany237
VersionInfoDescription=AutoHibernate Setup
VersionInfoProductName=Automatic Hibernation
VersionInfoCopyright=© 2026 Nieznany237 (MIT License)

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[UninstallDelete]
Type: filesandordirs; Name: "{userappdata}\Nieznany237\AutoHibernate"

[Files]
Source: "..\main.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files.

[Icons]
Name: "{group}\AutoHibernate"; Filename: "{app}\AutoHibernate.exe"
Name: "{group}\AutoHibernate (60 s)"; Filename: "{app}\AutoHibernate.exe"; Parameters: "-t 60"
Name: "{autodesktop}\AutoHibernate"; Filename: "{app}\AutoHibernate.exe"; Tasks: desktopicon
