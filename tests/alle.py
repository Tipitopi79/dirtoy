# Alle Tests nacheinander; zeigt je Test nur das Ergebnis, ausfuehrlich nur bei Fehlern. Dauer etwa 30 Minuten.
# Start: python tests/alle.py            (mit --github zusaetzlich das echte Update ueber GitHub, nach einer Veroeffentlichung)
# Die Fenstertests laufen zweimal: wie eingestellt und mit erzwungener Animation (bei Remote Desktop ist sie sonst aus).
import os, subprocess, sys, tempfile
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
py = sys.executable; ps = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File']
tmp = tempfile.mkdtemp(prefix='dirtoy-alle-')
anim = os.path.join(tmp, 'DirToy.ps1')
s = open(os.path.join(R, 'DirToy.ps1'), encoding='utf-8-sig', newline='').read(); m = '[System.Windows.SystemParameters]::ClientAreaAnimation'
assert s.count(m) == 1; open(anim, 'w', encoding='utf-8-sig', newline='').write(s.replace(m, '$true'))
t = lambda n: os.path.join(T, n)
L = [('kern', ps + [t('test-kern.ps1')], {}), ('vergleich', [py, t('vergleich.py'), 'v1.7.6', '20'], {}),
     ('fenster', [py, t('test-fenster.py')], {}), ('bedienung', [py, t('test-bedienung.py')], {}),
     ('dialoge dunkel', [py, t('test-dialoge.py'), '--bilder', tmp], {'DIRTOY_TEST_DESIGN': 'dunkel'}),
     ('dialoge hell', [py, t('test-dialoge.py'), '--bilder', tmp], {'DIRTOY_TEST_DESIGN': 'hell'}),
     ('ablauf', [py, t('test-ablauf.py')], {}), ('skalierung', [py, t('test-skalierung.py')], {}),
     ('loeschen', ps + [t('test-loeschen.ps1')], {}), ('update', ps + [t('test-update.ps1')], {}), ('signatur', ps + [t('test-signatur.ps1')], {}),
     ('netz', [py, t('test-netz.py')], {}), ('echt', [py, t('test-echt.py')], {}),
     ('fenster mit Animation', [py, t('test-fenster.py')], {'DIRTOY_TEST_PS1': anim}), ('bedienung mit Animation', [py, t('test-bedienung.py')], {'DIRTOY_TEST_PS1': anim}),
     ('ablauf mit Animation', [py, t('test-ablauf.py')], {'DIRTOY_TEST_PS1': anim}),
     ('build', ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(R, 'build.ps1'), '-Check'], {})]
if '--github' in sys.argv: L.append(('github', [py, t('test-github.py')], {}))
schlecht = []
for n, c, e in L:
    r = subprocess.run(c, capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8', **e))
    o = (r.stdout or '').splitlines()
    oks = sum(l.lstrip().lower().startswith('ok') for l in o)
    if r.returncode == 0: print(f'ok      {n} ({oks} Pruefungen)', flush=True); continue
    schlecht.append(n); f = [l for l in o if l.lstrip().startswith('FEHLER') and 'FEHLER 0' not in l]
    print(f'FEHLER  {n} (Exit {r.returncode})\n    ' + '\n    '.join((f or o[-15:])[:25]) + ('\n    ' + r.stderr.strip()[-600:] if (r.stderr or '').strip() else ''), flush=True)
try: __import__('shutil').rmtree(tmp)
except Exception: pass
print('ALLES OK' if not schlecht else f"{len(schlecht)} FEHLER: {', '.join(schlecht)}")
sys.exit(1 if schlecht else 0)
