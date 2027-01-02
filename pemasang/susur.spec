# Dijalankan oleh .github/workflows/windows.yml: pyinstaller pemasang/susur.spec
import ast, glob, os, re, sys

from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
                                                 VarStruct, VSVersionInfo)

# pykakasi, pypinyin, dan Sudachi dipasang terpisah (susur-romaji dan susur-sudachi), jadi PyInstaller tidak tahu modul bawaan Python yang dipakainya
modul = set()
for f in glob.glob('build/lib/**/*.py', recursive=True) + glob.glob('build/sudachi/**/*.py', recursive=True):
    with open(f, encoding='utf-8') as h:
        for n in ast.walk(ast.parse(h.read())):
            if isinstance(n, ast.Import):
                modul |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not n.level:
                modul |= {n.module, *(f'{n.module}.{a.name}' for a in n.names)}
modul = {m for m in modul if m.split('.')[0] in sys.stdlib_module_names}
assert modul and os.path.isdir('build/sudachi'), 'build/lib atau build/sudachi kosong'

# nama dan versi yang tampil di Properties; versinya sama dengan paket .deb dan pemasangnya
with open(os.path.join(SPECPATH, 'buat-deb.sh'), encoding='utf-8') as h:
    versi = re.search(r'^versi=([\d.]+)', h.read(), re.M)[1]
nomor = tuple([*map(int, versi.split('.')), 0, 0, 0][:4])
keterangan = VSVersionInfo(ffi=FixedFileInfo(filevers=nomor, prodvers=nomor), kids=[
    StringFileInfo([StringTable('040904B0', [StringStruct(k, v) for k, v in {
        'CompanyName': 'Madlest', 'FileDescription': 'Susur', 'FileVersion': versi, 'InternalName': 'susur',
        'LegalCopyright': 'Copyright (c) 2026 Madlest. MIT License.', 'OriginalFilename': 'susur.exe',
        'ProductName': 'Susur', 'ProductVersion': versi}.items()])]),
    VarFileInfo([VarStruct('Translation', [0x409, 1200])])])

KODE = os.path.abspath(os.path.join(SPECPATH, '..', 'kode'))      # pathex dibaca dari folder kerja, bukan dari sini
# python3.dll dibutuhkan modul abi3 milik Sudachi
a = Analysis(['../susur.py'], pathex=[KODE], binaries=[(os.path.join(sys.base_prefix, 'python3.dll'), '.')],
             datas=[('../build/susur.png', '.')], hiddenimports=['romaji', *sorted(modul)],
             hooksconfig={'gi': {'icons': ['Adwaita'], 'themes': ['Adwaita'], 'languages': ['id'],
                                 'module-versions': {'Gtk': '3.0', 'Gdk': '3.0', 'PangoCairo': '1.0'}}},
             excludes=['tkinter', 'pykakasi', 'pypinyin', 'wrapt', 'deprecated', 'jaconv',
                       'sudachipy', 'sudachidict_small'])
kurang = {'utama', 'romaji', 'pembaruan', 'windows', 'gaya_windows', 'pengaturan', 'sambutan', 'suara', 'lengkap'} - {n for n, *_ in a.pure}
assert not kurang, f'tidak ikut terbungkus: {kurang}'
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name='susur', console=False, icon='../build/susur.ico',
          version=keterangan)
COLLECT(exe, a.binaries, a.datas, name='susur')
