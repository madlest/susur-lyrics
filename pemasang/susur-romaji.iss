; pykakasi (GPL-3.0-or-later) dan pypinyin (MIT), terpisah dari Susur seperti paket .deb-nya
[Setup]
AppId={{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A02}
AppName=Susur romaji
AppVersion={#Versi}
AppPublisher=Madlest
AppPublisherURL=https://github.com/madlest/susur-lyrics
; yang tampil di Properties file pemasangnya; nomornya hanya boleh angka dan titik
VersionInfoVersion={#StringChange(Versi, "-", ".")}
VersionInfoProductTextVersion={#Versi}
VersionInfoProductName=Susur
VersionInfoDescription=Susur romaji setup
; di dalam folder Susur: romaji.py mencarinya di lib, di sebelah susur.exe
DefaultDirName={localappdata}\Programs\Susur\lib
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=susur-romaji-{#Versi}-setup
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\build\lib\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
