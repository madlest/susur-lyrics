# Dijalankan oleh .github/workflows/windows.yml: pyinstaller pemasang/susur.spec
import ast, glob, sys

# pykakasi dan pypinyin dipasang terpisah (susur-romaji), jadi PyInstaller tidak tahu modul bawaan Python yang dipakainya
modul = set()
for f in glob.glob('build/lib/**/*.py', recursive=True):
    with open(f, encoding='utf-8') as h:
        for n in ast.walk(ast.parse(h.read())):
            if isinstance(n, ast.Import):
                modul |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not n.level:
                modul |= {n.module, *(f'{n.module}.{a.name}' for a in n.names)}
modul = {m for m in modul if m.split('.')[0] in sys.stdlib_module_names}
assert modul, 'build/lib kosong'

a = Analysis(['../susur.py'], pathex=['..'], datas=[('../build/susur.png', '.')], hiddenimports=['romaji', *sorted(modul)],
             hooksconfig={'gi': {'icons': ['Adwaita'], 'themes': ['Adwaita'], 'languages': ['id'],
                                 'module-versions': {'Gtk': '3.0', 'Gdk': '3.0', 'PangoCairo': '1.0'}}},
             excludes=['tkinter', 'pykakasi', 'pypinyin', 'wrapt', 'deprecated', 'jaconv'])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name='susur', console=False, icon='../build/susur.ico')
COLLECT(exe, a.binaries, a.datas, name='susur')
