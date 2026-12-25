; Sudachi (Apache-2.0), tambahan opsional untuk romaji yang lebih tepat; terpisah seperti paket .deb-nya
[Setup]
AppId={{0C6B4A5E-93D7-4B1F-8E52-7A9D3C1F6E48}
AppName=Susur Sudachi
AppVersion={#Versi}
AppPublisher=Madlest
AppPublisherURL=https://github.com/madlest/susur-lyrics
; yang tampil di Properties file pemasangnya; nomornya hanya boleh angka dan titik
VersionInfoVersion={#StringChange(Versi, "-", ".")}
VersionInfoProductTextVersion={#Versi}
VersionInfoProductName=Susur
VersionInfoDescription=Susur Sudachi setup
; di dalam folder Susur: romaji.py mencarinya di lib, di sebelah susur.exe
DefaultDirName={localappdata}\Programs\Susur\lib
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=susur-sudachi-{#Versi}-setup
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\build\sudachi\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
