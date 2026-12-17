# Echtes Update ueber GitHub nach einer Veroeffentlichung: 1.7.6 und das vorige Release aktualisieren sich auf das neueste,
# mit der echten Signatur; Gegenprobe mit fremdem Schluessel wird abgelehnt. Braucht Internet.
# Start: python tests/test-github.py
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, uuid
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S)
sys.path.insert(0, S); sys.argv = sys.argv[:1]
for k in ('DIRTOY_DATA', 'DIRTOY_TEST_PS1'): os.environ.pop(k, None)
import fenster as F
fails = 0
def ck(n, c, x=''):
    global fails
    if not c: fails += 1
    print(('ok     ' if c else 'FEHLER ') + n, '' if c else repr(x)[:600], flush=True)
git = lambda t: subprocess.run(['git', '-C', R, 'show', t + ':DirToy.ps1'], capture_output=True).stdout
# Neuestes Release-Tag gegen das davor: beide so, wie sie auf GitHub liegen
tags = [x for x in subprocess.run(['git', '-C', R, 'tag', '--list', 'v2.*', '--sort=-v:refname'], capture_output=True, text=True).stdout.split() if x.count('.') == 2]
NEU, VOR = tags[0][1:], tags[1][1:]
latest = json.loads(urllib.request.urlopen('https://api.github.com/repos/Tipitopi79/dirtoy/releases/latest', timeout=30).read())['tag_name']
assert latest == 'v' + NEU, f'GitHub meldet {latest}, neuestes Tag ist v{NEU}: erst veroeffentlichen'
print('Update-Test ueber GitHub:', VOR, '->', NEU)
neu = git('v' + NEU); alt = git('v1.7.6')
v199 = git('v' + VOR); assert v199.count(f"$script:version = '{VOR}'".encode()) == 1   # echtes, unveraendertes Vorgaenger-Release
tmpd = tempfile.mkdtemp(); pfx = os.path.join(tmpd, 'f.pfx')
cert = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', S + r'\wegwerfschluessel.ps1', 'neu', pfx], capture_output=True, text=True).stdout.strip()
fremd, n = re.subn(rb"signingCert = 'MII[^']+'", b"signingCert = '" + cert.encode() + b"'", v199); assert n == 1 and cert.startswith('MII')
rd = lambda p: open(p, 'rb').read()
def warte(f, sec):
    e = time.time() + sec
    while time.time() < e:
        if f(): return True
        time.sleep(.5)
    return False
def test(name, code, wpf, ablehnen=False):
    print('==', name)
    base = os.path.join(tempfile.gettempdir(), 'DirToy Prüfung ' + uuid.uuid4().hex[:6]); P = os.path.join(base, 'P'); D = os.path.join(P, 'DirToy-Daten'); os.makedirs(D); ps1 = os.path.join(P, 'DirToy.ps1')
    A, B = os.path.join(base, 'Ä'), os.path.join(base, 'B'); os.makedirs(A); os.makedirs(B)
    open(ps1, 'wb').write(code)
    json.dump(dict(ShortcutAsked=True, UpdateCheck=True, Theme='dunkel', ShowResult=False), open(os.path.join(D, 'einstellungen.json'), 'w'))
    t = [dict(Id='1' * 32, Name='Probe', A=A, B=B, Mode=0, Exclude='Thumbs.db', ExcludeDirs=[], Schedule=None, SchedName='', AutoLnk='')]
    json.dump(t, open(os.path.join(D, 'aufgaben.json'), 'w'))
    def pids():
        o = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File', S + r'\echt.ps1', '-Ps1', ps1, '-Akt', 'proz', '-Nm', 'x', '-Arg1', P], capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=0x08000000).stdout
        return [int(x) for x in o.split() if x.isdigit()]
    def fen(title=None, sec=40):
        e = time.time() + sec
        while time.time() < e:
            for p in pids():
                for h in F.tops(p):
                    x = F.text(h)
                    if (x == title) if title else x.startswith('DirToy'): time.sleep(.8); return p, h
            time.sleep(.5)
        raise RuntimeError(f'kein Fenster {title}')
    def kinder(h):
        r = []; cb = F.CB(lambda c, _: (r.append(c), True)[1]); F.u.EnumChildWindows(h, cb, 0); return r
    def wf(h, x):
        for c in kinder(h):
            if F.text(c).startswith(x): F.u.PostMessageW(c, 0xF5, 0, 0); return
        raise RuntimeError(f'Knopf {x} fehlt')
    try:
        subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-WindowStyle', 'Hidden', '-File', ps1], creationflags=0x08000000)
        p, h = fen()
        if wpf:
            ck(f'Programm meldet Update {NEU} von selbst', warte(lambda: f'Update verfügbar: {NEU}' in F.uia('get', h, 'btnUpd').get('name', ''), 30), F.uia('get', h, 'btnUpd'))
            F.mklick(h, 'btnUpd'); d = fen('DirToy - Update')[1]; F.mklick(d, 'go')
            time.sleep(1.5); F.click(fen('DirToy - Update')[1], 'Ja')
        else:
            ck('1.7.6 zeigt Update-Knopf', warte(lambda: any(F.text(c).startswith(f'Update verfügbar: {NEU}') for c in kinder(h)), 30), [F.text(c) for c in kinder(h)])
            wf(h, 'Update verfügbar'); time.sleep(1); wf(fen('DirToy - Update')[1], 'Jetzt aktualisieren'); time.sleep(1.5); wf(fen('DirToy - Update')[1], 'Ja')
        if ablehnen:
            time.sleep(6); d = fen('DirToy - Update')[1]; tx = F.uia('get', d, 'msgText').get('name', '')
            ck('abgelehnt, nichts geaendert', 'Signatur' in tx and 'fehlgeschlagen' in tx and rd(ps1) == code and not os.path.exists(ps1 + '.neu'), tx); return
        ck('Datei ist genau die von GitHub', warte(lambda: rd(ps1) == neu, 40))
        ck('altes Fenster weg', warte(lambda: not F.u.IsWindow(h), 30)); p2, h2 = fen()
        ck(f'{NEU} startet neu', p2 != p and NEU in F.text(h2), F.text(h2))
        ck('Sicherung der alten Datei', any(rd(os.path.join(P, f)) == code for f in os.listdir(P) if '.bak-' in f), os.listdir(P))
        ck('Aufgabe uebernommen', F.uia('get', h2, 'tbA').get('value') == A and F.uia('get', h2, 'tbName').get('value') == 'Probe')
        F.mklick(h2, 'lblVer'); d = fen('DirToy - Update')[1]; ck(f'{NEU} meldet: aktuell', NEU in F.uia('get', d, 'sub').get('name', ''), (F.uia('get', d, 'head'), F.uia('get', d, 'sub')))
        ck('keine Fehlerdatei', not os.path.exists(os.path.join(D, 'fehler.log')))
    except Exception as e: ck('Ablauf', False, e)
    finally:
        for q in pids(): subprocess.run(['taskkill', '/PID', str(q), '/F'], capture_output=True)
        time.sleep(1); shutil.rmtree(base, ignore_errors=True); print('   Testordner weg:', not os.path.exists(base), flush=True)
test(f'1.7.6 -> {NEU} (unveraendertes 1.7.6)', alt, False)
test(f'unveraendertes {VOR} -> echtes {NEU} mit der echten Signatur', v199, True)
test('Gegenprobe: fremder Schluessel eingebaut -> muss ablehnen', fremd, True, True)
shutil.rmtree(tmpd, ignore_errors=True); print('Fehler:', fails)
sys.exit(1 if fails else 0)
