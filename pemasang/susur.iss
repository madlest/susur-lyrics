; Inno Setup. Versi diberikan dari luar: iscc /DVersi=0.3.0 /DVersiSudachi=0.7.0-1 /DHashSudachi=... pemasang\susur.iss
; Sudachi tidak ikut di sini, tetapi diunduh dari rilis yang sama kalau dicentang. Hash-nya harus milik file di rilis itu
#ifndef AlamatSudachi
  #define AlamatSudachi "https://github.com/madlest/susur-lyrics/releases/download/v" + Versi + "/susur-sudachi-" + VersiSudachi + "-setup.exe"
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

[Run]
Filename: "{tmp}\sudachi.exe"; Parameters: "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"; StatusMsg: "Installing Sudachi..."; Check: SudachiTerunduh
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

var
  HalamanSudachi: TInputOptionWizardPage;
  HalamanUnduh: TDownloadWizardPage;
  Terunduh: Boolean;

function AdaSudachi: Boolean;
begin
  Result := DirExists(ExpandConstant('{localappdata}\Programs\Susur\lib\sudachidict_small'));
end;

function SudachiTerunduh: Boolean;
begin
  Result := Terunduh;
end;

{ mati secara bawaan; tanpa jendela dinyalakan dengan /sudachi=1 }
procedure InitializeWizard;
begin
  HalamanSudachi := CreateInputOptionPage(wpSelectTasks, 'More accurate romaji (optional)',
    'Do you listen to Japanese songs?',
    'Sudachi writes romaji under Japanese lyrics when the lyrics service has none.' + #13#10#13#10 +
    'Pros:' + #13#10 +
    '  +  Reads kanji from the whole sentence, so it is more accurate' + #13#10 +
    '  +  Faster and uses less memory than the smaller "Susur romaji" package' + #13#10 +
    '  +  Works offline, and lyrics are not sent anywhere' + #13#10#13#10 +
    'Cons:' + #13#10 +
    '  -  Downloads about 30 MB now and takes 115 MB of disk space' + #13#10 +
    '  -  Still gets some names and unusual readings wrong' + #13#10 +
    '  -  Japanese only; pinyin for Mandarin needs "Susur romaji"' + #13#10#13#10 +
    'You can remove it later in the list of installed apps.', False, False);
  HalamanSudachi.Add('Download and install Sudachi');
  HalamanSudachi.Values[0] := ExpandConstant('{param:sudachi|0}') = '1';
  HalamanUnduh := CreateDownloadPage('Downloading Sudachi', 'This add-on gives more accurate romaji for Japanese lyrics.', nil);
end;

function ShouldSkipPage(Halaman: Integer): Boolean;
begin
  Result := (Halaman = HalamanSudachi.ID) and AdaSudachi;
end;

{ Susur tetap dipasang kalau unduhannya gagal atau dibatalkan }
function NextButtonClick(Halaman: Integer): Boolean;
begin
  Result := True;
  if (Halaman = wpReady) and (Pid = 0) and HalamanSudachi.Values[0] and not AdaSudachi then begin
    HalamanUnduh.Clear;
    HalamanUnduh.Add('{#AlamatSudachi}', 'sudachi.exe', '{#HashSudachi}');
    HalamanUnduh.Show;
    try
      try
        HalamanUnduh.Download;
        Terunduh := True;
      except
        Log('Sudachi: ' + GetExceptionMessage);
        SuppressibleMsgBox('Sudachi was not downloaded, so Susur will be installed without it. ' +
          'You can add it later by running this setup again.', mbInformation, MB_OK, IDOK);
      end;
    finally
      HalamanUnduh.Hide;
    end;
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
