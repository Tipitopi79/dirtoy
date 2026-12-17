# Echte Ablaeufe: Zeitplan im Windows-Aufgabenplaner, Lauf ohne Fenster, Update ueber einen lokalen Test-Server mit Wegwerf-Schluessel.
# Start: python tests/test-echt.py
import re, datetime as dt, hashlib, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, uuid
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S)
sys.path.insert(0, S); sys.argv = sys.argv[:1]
for k in ('DIRTOY_DATA', 'DIRTOY_TEST_PS1'): os.environ.pop(k, None)
import fenster as F
fails = 0
def ck(n, c, x=''):
    global fails
    if not c: fails += 1
    print(('ok     ' if c else 'FEHLER ') + n, '' if c else repr(x), flush=True)
base = os.path.join(tempfile.gettempdir(), 'DirToy Prüfung ' + uuid.uuid4().hex[:6]); P = os.path.join(base, 'Programm'); os.makedirs(P)
A, B = os.path.join(base, 'Ordner Ä'), os.path.join(base, 'Ordner B'); os.makedirs(A); os.makedirs(B)
nm = 'DirToy-Test-' + uuid.uuid4().hex[:6]; ps1 = os.path.join(P, 'DirToy.ps1'); D = os.path.join(P, 'DirToy-Daten')
def ps(akt, arg='', name=None):
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File', S + r'\echt.ps1', '-Ps1', ps1, '-Akt', akt, '-Nm', name or nm, '-Arg1', arg], capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=0x08000000)
    return (r.stdout + (' ERR ' + r.stderr if r.stderr.strip() else '')).strip()
def rd(p): return open(p, 'rb').read()
def put(p, t): open(p, 'w', encoding='utf-8').write(t)
def ls(d): return sorted(os.listdir(d))
def warte(f, sec):
    e = time.time() + sec
    while time.time() < e:
        if f(): return True
        time.sleep(.5)
    return False
# --- "GitHub" auf 127.0.0.1
latest = ['2.0.0']; files = {}; hits = []
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        hits.append(s.path)
        if s.path.endswith('/releases/latest'): b = json.dumps(dict(tag_name='v' + latest[0], html_url='x', body='Testnotiz')).encode()
        else: b = (sigs if s.path.endswith('.sig') else files).get(s.path.split('/')[-2].lstrip('v'))
        s.send_response(200 if b else 404); s.end_headers()
        if b: s.wfile.write(b)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f'http://127.0.0.1:{srv.server_port}/'
def patch(b, ver=None):
    b = b.replace(b'\r\n', b'\n')
    for x in (b'https://api.github.com/', b'https://raw.githubusercontent.com/'):
        assert b.count(x) == 1, (x, b.count(x)); b = b.replace(x, U.encode())
    if ver: b, k = re.subn(rb"\$script:version = '2\.0\.\d+'", f"$script:version = '{ver}'".encode(), b); assert k == 1
    return b
old = patch(subprocess.run(['git', '-C', R, 'show', 'v1.7.6:DirToy.ps1'], capture_output=True).stdout)
import re
def sg(*a):
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', S + r'\wegwerfschluessel.ps1', *a], capture_output=True, text=True, creationflags=0x08000000); assert r.returncode == 0, r.stderr; return r.stdout.strip()
pfx, pfx2 = os.path.join(base, 'echt.pfx'), os.path.join(base, 'fremd.pfx'); cert = sg('neu', pfx); sg('neu', pfx2)
new = rd(R + r'\DirToy.ps1'); new, n_ = re.subn(rb"signingCert = 'MII[^']+'", b"signingCert = '" + cert.encode() + b"'", new); assert n_ == 1
files['2.0.0'] = patch(new, '2.0.0'); files['2.0.1'] = patch(new, '2.0.1')
def sign(b, k):
    f = os.path.join(base, 'zusig.ps1'); open(f, 'wb').write(b); return sg('sig', k, f).encode()
sigs = {'2.0.1': sign(files['2.0.1'], pfx2)}   # erst fremder Schluessel
open(ps1, 'wb').write(old)
os.makedirs(D); put(D + r'\einstellungen.json', json.dumps(dict(ShortcutAsked=True, UpdateCheck=True, Theme='dunkel', ShowResult=False)))
def pids(): return [int(x) for x in ps('proz', P).split() if x.isdigit()]
def fen(title=None, sec=30):
    e = time.time() + sec
    while time.time() < e:
        for p in pids():
            for h in F.tops(p):
                t = F.text(h)
                if (t == title) if title else t.startswith('DirToy'): time.sleep(.8); return p, h
        time.sleep(.5)
    raise SystemExit(f'kein Fenster {title}: {[(p, [F.text(h) for h in F.tops(p)]) for p in pids()]}')
def kinder(h):
    r = []; cb = F.CB(lambda c, _: (r.append(c), True)[1]); F.u.EnumChildWindows(h, cb, 0); return r
def wf(h, t):
    for c in kinder(h):
        if F.text(c).startswith(t): F.u.PostMessageW(c, 0xF5, 0, 0); return
    raise SystemExit(f'WinForms-Knopf {t} fehlt: {[F.text(c) for c in kinder(h)]}')
def start():
    subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-WindowStyle', 'Hidden', '-File', ps1], creationflags=0x08000000)
def fertig(vor):   # wartet auf Ende des geplanten Laufs
    warte(lambda: ps('info').split('|')[0] == 'Ready', 60); return ps('info')
vorher = ps('liste')
try:
    # 1) 1.7.6 legt Zeitplan an, Windows startet ihn zur Uhrzeit
    put(A + r'\eins.txt', '1'); put(A + r'\zwei ü.txt', '2'); put(B + r'\drei.txt', '3')
    z = (dt.datetime.now() + dt.timedelta(seconds=75)).replace(second=0)
    id_ = ps('neu', f'{A}|{B}|{z:%H:%M}'); ck('1.7.6 legt echten Zeitplan an', len(id_) == 32, id_)
    xml1 = ps('xml')
    st = D + rf'\state\{id_}.state'
    ck('1.7.6: Windows startet zur Uhrzeit ' + f'{z:%H:%M}', warte(lambda: os.path.exists(st), 150))
    i = fertig(0); ck('1.7.6: Ergebnis 0', i.split('|')[1] == '0', i)
    alle3 = ['drei.txt', 'eins.txt', 'zwei ü.txt']; ck('1.7.6: beide Seiten gleich', ls(A) == alle3 == ls(B), (ls(A), ls(B)))
    # 2) Update durch Klicken in 1.7.6
    j1, s1 = rd(D + r'\aufgaben.json'), rd(st)
    # fehlerhafte Downloads lassen alles unveraendert
    for n, b in (('zu klein', b'x' * 100), ('kaputt', files['2.0.0'][:90000] + b'\nfunction {{{'), ('falsche Version', files['2.0.1'])):
        f = os.path.join(base, 'boese.ps1'); open(f, 'wb').write(b); o = ps('inst', '2.0.0|' + 'file:///' + f.replace('\\', '/').replace(' ', '%20'))
        ck(f'Update abgelehnt: {n}', o.startswith('FEHLER') and rd(ps1) == old and not os.path.exists(ps1 + '.neu'), o)
    start(); p, h = fen()
    ck('1.7.6 zeigt Update-Knopf', warte(lambda: any(F.text(c).startswith('Update verfügbar: 2.0.0') for c in kinder(h)), 20), [F.text(c) for c in kinder(h)])
    wf(h, 'Update verfügbar'); time.sleep(1); wf(fen('DirToy - Update')[1], 'Jetzt aktualisieren'); time.sleep(1.5); wf(fen('DirToy - Update')[1], 'Ja')
    ck('Datei ist 2.0.0 (LF wie von GitHub)', warte(lambda: rd(ps1) == files['2.0.0'], 20))
    ck('altes Fenster weg', warte(lambda: not F.u.IsWindow(h), 20)); p2, h2 = fen(); ck('2.0 startet neu', p2 != p)
    ck('Sicherung .bak-1.7.6 stimmt', rd(ps1 + '.bak-1.7.6') == old)
    time.sleep(3); ck('keine Warnung, nur Hauptfenster', len([x for x in F.tops(p2) if F.text(x)]) == 1, [F.text(x) for x in F.tops(p2)])
    lab = F.uia('get', h2, 'lblSched').get('name', ''); ck('2.0 zeigt Zeitplan', f'{z:%H:%M}' in lab and 'ACHTUNG' not in lab, lab)
    ck('2.0 zeigt Ordner und Name', F.uia('get', h2, 'tbA').get('value') == A and F.uia('get', h2, 'tbName').get('value') == nm)
    ck('Stand unveraendert', rd(st) == s1); a, b = json.loads(j1.decode('utf-8-sig')), json.loads(rd(D + r'\aufgaben.json').decode('utf-8-sig')); ck('Aufgaben unveraendert', a == b, (a, b))
    ck('Windows-Aufgabe unveraendert', ps('xml') == xml1)
    # 3) alter Zeitplan startet 2.0: Loeschung wird uebernommen (kein Erstabgleich)
    os.remove(A + r'\eins.txt'); put(B + r'\vier.txt', '4'); t0 = os.path.getmtime(st); ps('start')
    ck('alter Zeitplan startet 2.0', warte(lambda: os.path.getmtime(st) > t0, 60)); i = fertig(0); ck('2.0: Ergebnis 0', i.split('|')[1] == '0', i)
    ck('Loeschung uebernommen, Neues kopiert', ls(A) == ls(B) == ['drei.txt', 'vier.txt', 'zwei ü.txt'], (ls(A), ls(B)))
    lg = open(D + r'\sync.log', encoding='utf-8-sig').read(); ck('keine Fehler im Protokoll', 'FEHLER' not in lg, lg[-500:])
    # 4) Update aus 2.0 heraus (WPF)
    latest[0] = '2.0.1'; F.mklick(h2, 'lblVer'); d = fen('DirToy - Update')[1]; ck('2.0 bietet 2.0.1 an', '2.0.1' in F.uia('get', d, 'head').get('name', '') and '2.0.0' in F.uia('get', d, 'sub').get('name', ''))
    F.mklick(d, 'later'); time.sleep(1.5); ck('Spaeter: nichts geaendert', rd(ps1) == files['2.0.0'])
    for nn, sx in (('fremder Schluessel', sigs['2.0.1']), ('Signatur fehlt', None)):
        if sx: sigs['2.0.1'] = sx
        else: sigs.pop('2.0.1', None)
        F.mklick(h2, 'lblVer'); d = fen('DirToy - Update')[1]; F.mklick(d, 'go'); time.sleep(1.5); d = fen('DirToy - Update')[1]; F.click(d, 'Ja'); time.sleep(2)
        d = fen('DirToy - Update')[1]; tx = F.uia('get', d, 'msgText').get('name', ''); ck('2.0 lehnt ab: ' + nn, 'fehlgeschlagen' in tx and 'Signatur' in tx and rd(ps1) == files['2.0.0'] and not os.path.exists(ps1 + '.neu'), tx)
        F.click(d, 'OK'); time.sleep(1.5); ck('2.0 bleibt offen', F.u.IsWindow(h2))
    sigs['2.0.1'] = sign(files['2.0.1'].replace(b'\n', b'\r\n'), pfx)   # Entwickler signiert die CRLF-Datei, geliefert wird LF
    F.mklick(h2, 'lblVer'); d = fen('DirToy - Update')[1]; F.mklick(d, 'go'); time.sleep(1.5); d = fen('DirToy - Update')[1]; F.click(d, 'Ja')
    ck('2.0 aktualisiert auf 2.0.1', warte(lambda: rd(ps1) == files['2.0.1'], 20)); warte(lambda: not F.u.IsWindow(h2), 20); p3, h3 = fen()
    ck('2.0.1 laeuft, Sicherung da', p3 != p2 and rd(ps1 + '.bak-2.0.0') == files['2.0.0'])
    F.mklick(h3, 'lblVer'); d = fen('DirToy - Update')[1]; ck('2.0.1 meldet aktuell', '2.0.1' in F.uia('get', d, 'sub').get('name', '')); F.mklick(d, 'later'); time.sleep(1.5); F.u.PostMessageW(h3, 0x10, 0, 0); ck('Fenster schliesst', warte(lambda: not F.u.IsWindow(h3), 15))
    ck('keine Fehlerdatei', not os.path.exists(D + r'\fehler.log'))
    # 5) 2.0 legt alle Zeitplan-Arten an
    for n, arg, f in (('taeglich', '0|23:55|0', lambda o: 'Daily' in o[0] and 'T23:55' in o[1] and o[5] == 'True'), ('taeglich+Wiederholung', '0|00:05|1', lambda o: 'Daily' in o[0] and o[3] == 'PT1H' and o[4] == 'PT10H' and o[5] == 'False'),
                      ('woechentlich Mo+Mi', '1|08:30|0', lambda o: 'Weekly' in o[0] and o[2] == '10'), ('bei Anmeldung', '3|00:00|0', lambda o: 'Logon' in o[0]), ('alle 15 Min', '2|00:00|0', lambda o: o[3] == 'PT15M' and o[6] != '')):
        o = ps('typ', arg); q = o.split('|'); ck('2.0 Zeitplan ' + n, len(q) == 7 and f(q), o)
    # Intervall startet von selbst nach 1 Minute
    os.remove(B + r'\drei.txt'); t0 = os.path.getmtime(st)
    ck('Intervall startet von selbst', warte(lambda: os.path.getmtime(st) > t0, 130)); fertig(0); ck('Loeschung B->A uebernommen', ls(A) == ls(B) == ['vier.txt', 'zwei ü.txt'], (ls(A), ls(B)))
    o = ps('name', nm + '-neu'); ck('Umbenennen: alter Eintrag weg', o == f'DirToy - {nm}-neu' and 'ERR' in ps('xml'), o)
    ck('Zeitplan entfernen', ps('ende') == 'True' and 'ERR' in ps('xml', name=nm + '-neu'))
    # 6) Gegenprobe: ohne Stand wuerde die Loeschung NICHT uebernommen (der Test merkt also einen Erstabgleich)
    os.remove(st); os.remove(A + r'\vier.txt'); o = ps('lauf'); ck('Gegenprobe ohne Stand: Datei kommt zurueck', ls(A) == ['vier.txt', 'zwei ü.txt'], (o, ls(A)))
finally:
    print('restliche DirToy-Aufgaben:', ps('weg'))
    for p in pids(): subprocess.run(['taskkill', '/PID', str(p), '/F'], capture_output=True)
    ck('Windows-Aufgaben wie vorher', ps('liste') == vorher)
    time.sleep(1); shutil.rmtree(base, ignore_errors=True); print('Testordner weg:', not os.path.exists(base), '| Fehler:', fails)
sys.exit(1 if fails else 0)
