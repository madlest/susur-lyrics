; Inno Setup. Versi diberikan dari luar: iscc /DVersi=0.3.0 pemasang\susur.iss
[Setup]
AppId={{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A01}
AppName=Susur
AppVersion={#Versi}
AppPublisher=Madlest
AppPublisherURL=https://github.com/madlest/susur-lyrics
; yang tampil di Properties file pemasangnya; nomornya hanya boleh angka dan titik
VersionInfoVersion={#StringChange(Versi, "-", ".")}
VersionInfoProductTextVersion={#Versi}
VersionInfoProductName=Susur
VersionInfoDescription=Susur setup
VersionInfoCopyright=Copyright (c) 2026 Madlest. MIT License.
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

; pembaruan.py menjalankan pemasang ini dengan /perbarui=PID: tunggu Susur yang lama tertutup, lalu buka lagi
[Code]
function OpenProcess(Akses: DWORD; Waris: BOOL; Pid: DWORD): THandle; external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(H: THandle; Lama: DWORD): DWORD; external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(H: THandle): BOOL; external 'CloseHandle@kernel32.dll stdcall';

function Pid: Integer;
begin
  Result := StrToIntDef(ExpandConstant('{param:perbarui|0}'), 0);
end;

function InitializeSetup: Boolean;
var
  H: THandle;
begin
  if Pid > 0 then begin
    H := OpenProcess($100000, False, Pid);
    if H <> 0 then begin
      WaitForSingleObject(H, 20000);
      CloseHandle(H);
    end;
  end;
  Result := True;
end;

{ dipanggil juga kalau pemasangannya gagal, jadi Susur tetap terbuka lagi }
procedure DeinitializeSetup;
var
  Susur: String;
  Kode: Integer;
begin
  Susur := ExpandConstant('{localappdata}\Programs\Susur\susur.exe');
  if (Pid > 0) and FileExists(Susur) then
    Exec(Susur, '', '', SW_SHOWNORMAL, ewNoWait, Kode);
end;
