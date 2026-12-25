; Inno Setup. Versi diberikan dari luar: iscc /DVersi=0.3.0 pemasang\susur.iss
[Setup]
AppId={{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A01}
AppName=Susur
AppVersion={#Versi}
AppPublisher=Madlest
AppPublisherURL=https://github.com/madlest/susur-lyrics
DefaultDirName={localappdata}\Programs\Susur
DisableDirPage=yes
DisableProgramGroupPage=yes
; hanya untuk pengguna ini, jadi tidak butuh izin administrator
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; pembaca pemutar musik (SMTC) baru ada sejak Windows 10 1809
MinVersion=10.0.17763
; dipegang susur.exe selama berjalan
AppMutex=SusurBerjalan
SetupIconFile=..\build\susur.ico
UninstallDisplayIcon={app}\susur.exe
OutputDir=..\dist
OutputBaseFilename=susur-{#Versi}-setup
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: autostart; Description: "Start Susur when I sign in"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\susur\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\build\licenses\*"; DestDir: "{app}\licenses"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\Susur"; Filename: "{app}\susur.exe"; Parameters: "--pengaturan"; Comment: "Synced lyrics on the edge of your screen"
Name: "{userstartup}\Susur"; Filename: "{app}\susur.exe"; Tasks: autostart

[Run]
Filename: "{app}\susur.exe"; Parameters: "--pengaturan"; Description: "Open Susur"; Flags: nowait postinstall skipifsilent
