; Inno Setup. Versi diberikan dari luar: iscc /DVersi=0.3.0 /DVersiRomaji=2.3.0-3 /DHashRomaji=... /DVersiSudachi=0.7.0-1 /DHashSudachi=... pemasang\susur.iss
; Susur romaji dan Sudachi tidak ikut di sini, tetapi diunduh dari rilis yang sama kalau dicentang. Hash-nya harus milik file di rilis itu
#ifndef AlamatTambahan
  #define AlamatTambahan "https://github.com/madlest/susur-lyrics/releases/download/v" + Versi + "/"
#endif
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
; disalin mulai.py ke folder Startup kalau pengguna menyalakannya nanti di pengaturan
Name: "{app}\Susur"; Filename: "{app}\susur.exe"

[UninstallDelete]
Type: files; Name: "{userstartup}\Susur.lnk"

[Registry]
; pilihan nyala atau mati dari mulai.py atau Task Manager; hanya dihapus saat Susur dihapus, tidak ditulis di sini
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder"; ValueType: none; ValueName: "Susur.lnk"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{tmp}\romaji.exe"; Parameters: "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"; StatusMsg: "Installing Susur romaji..."; Check: SudahDiunduh(0)
Filename: "{tmp}\sudachi.exe"; Parameters: "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"; StatusMsg: "Installing Susur Sudachi..."; Check: SudahDiunduh(1)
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

{ tambahan: 0 = Susur romaji, 1 = Susur Sudachi }
var
  HalamanTambahan: TInputOptionWizardPage;
  HalamanUnduh: TDownloadWizardPage;
  Terunduh: array[0..1] of Boolean;

function Ada(Nomor: Integer): Boolean;
var
  Isi: String;
begin
  if Nomor = 0 then Isi := 'pykakasi' else Isi := 'sudachidict_small';
  Result := DirExists(ExpandConstant('{localappdata}\Programs\Susur\lib\') + Isi);
end;

function SudahDiunduh(Nomor: Integer): Boolean;
begin
  Result := Terunduh[Nomor];
end;

{ mati secara bawaan; tanpa jendela dinyalakan dengan /romaji=1 dan /sudachi=1 }
procedure InitializeWizard;
begin
  HalamanTambahan := CreateInputOptionPage(wpSelectTasks, 'Romaji and pinyin (optional)',
    'Do you listen to Japanese or Mandarin songs?',
    'These add-ons write Latin text under the lyrics when the lyrics service has none. They work offline.' + #13#10#13#10 +
    'Susur romaji' + #13#10 +
    '  +  Romaji for Japanese and pinyin for Mandarin' + #13#10 +
    '  +  Small: downloads about 5 MB' + #13#10 +
    '  -  Picks the wrong reading for some kanji' + #13#10#13#10 +
    'Susur Sudachi' + #13#10 +
    '  +  Reads kanji from the whole sentence, so it is more accurate, and faster' + #13#10 +
    '  -  Japanese only; downloads about 30 MB and takes 115 MB of disk space' + #13#10#13#10 +
    'If you install both, Sudachi is used for Japanese. You can also add them later in the Susur settings.', False, False);
  HalamanTambahan.Add('Download and install Susur romaji');
  HalamanTambahan.Add('Download and install Susur Sudachi');
  HalamanTambahan.Values[0] := Ada(0) or (ExpandConstant('{param:romaji|0}') = '1');
  HalamanTambahan.Values[1] := Ada(1) or (ExpandConstant('{param:sudachi|0}') = '1');
  { yang sudah terpasang tetap tercentang dan tidak bisa diubah di sini }
  HalamanTambahan.CheckListBox.ItemEnabled[0] := not Ada(0);
  HalamanTambahan.CheckListBox.ItemEnabled[1] := not Ada(1);
  HalamanUnduh := CreateDownloadPage('Downloading add-ons', 'Romaji and pinyin for lyrics.', nil);
end;

function ShouldSkipPage(Halaman: Integer): Boolean;
begin
  Result := (Halaman = HalamanTambahan.ID) and Ada(0) and Ada(1);
end;

{ Susur tetap dipasang kalau unduhannya gagal atau dibatalkan }
procedure Unduh(Nomor: Integer; Sebutan, Alamat, Berkas, Hash: String);
begin
  if Terunduh[Nomor] or Ada(Nomor) or not HalamanTambahan.Values[Nomor] then
    Exit;
  HalamanUnduh.Clear;
  HalamanUnduh.Add(Alamat, Berkas, Hash);
  HalamanUnduh.Show;
  try
    try
      HalamanUnduh.Download;
      Terunduh[Nomor] := True;
    except
      Log(Sebutan + ': ' + GetExceptionMessage);
      SuppressibleMsgBox(Sebutan + ' was not downloaded, so Susur will be installed without it. ' +
        'You can add it later in the Susur settings, on the "Lyrics" page.', mbInformation, MB_OK, IDOK);
    end;
  finally
    HalamanUnduh.Hide;
  end;
end;

function NextButtonClick(Halaman: Integer): Boolean;
begin
  Result := True;
  if (Halaman = wpReady) and (Pid = 0) then begin
    Unduh(0, 'Susur romaji', '{#AlamatTambahan}susur-romaji-{#VersiRomaji}-setup.exe', 'romaji.exe', '{#HashRomaji}');
    Unduh(1, 'Susur Sudachi', '{#AlamatTambahan}susur-sudachi-{#VersiSudachi}-setup.exe', 'sudachi.exe', '{#HashSudachi}');
  end;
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
