# Ziel ist ein Laufwerk (subst), das mitten im Lauf verschwindet: Lauf endet sauber, nichts geht verloren, der naechste Lauf holt alles nach.
# Start: python tests/test-netz.py
import os, sys, string
sys.argv = sys.argv[:1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
q = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test-ablauf.py'), encoding='utf-8').read(); exec(q[:q.index("print('== Abbrechen bei vielen")])
X = next(c for c in 'XWVUT' if not os.path.exists(c + ':\\')) + ':'
def an(d): subprocess.run(['subst', X, d], check=True)
def aus(): subprocess.run(['subst', X, '/d'], capture_output=True)
def warn(l, sec=60):   # wartet auf Lauf-Ende, beantwortet Fenster mit Nein/OK und meldet sie
    e = time.time() + sec; mel = []
    while time.time() < e:
        for h in F_tops(l):
            t = uia('get', h, 'msgText').get('name', ''); mel.append(t[:110])
            try: click(h, 'Nein')
            except SystemExit: click(h, 'OK')
            time.sleep(1)
        s = mstatus(l.m)
        if s in ('Fertig.', 'Abgebrochen.') : return s, mel
        time.sleep(.1)
    return 'ZEIT ' + s, mel
def F_tops(l): return [h for h in tops(l.p.pid) if h != l.m and text(h)]
for modus in (0, 1, 2):
  for fall in ('viele', 'gross'):
    with Lauf() as l:
        print('== Netz weg, Modus', modus, fall); an(l.B); echtB = l.B; l.paare[0] = (l.A, X + '\\')
        try:
            # Ausgangsstand: alles gleich
            viele(l.A, 40); l.start((modus,)); l.klick('Synchronisieren'); l.status('Fertig.'); check('Ausgang gleich', dateien(l.A) == dateien(echtB))
            # Aenderungen: neu in A, 3 in A geloescht, 2 neue in B
            for k in range(3): os.remove(os.path.join(l.A, 'o1', f'f{k * 10 + 1:05}.txt'))
            for k in range(2): open(os.path.join(echtB, f'nurB{k}.txt'), 'w').write('b')
            if fall == 'viele': viele(os.path.join(l.A, 'neu'), 2500)
            else: gross(os.path.join(l.A, 'gross.bin'), 4000)
            vorA = dateien(l.A); vorB = dateien(echtB); l.klick('Synchronisieren')
            e = time.time() + 30
            while time.time() < e:
                if fall == 'gross' and any(f.endswith('.dirtoy-tmp') for f in dateien(echtB)): break
                if fall == 'viele' and len(dateien(echtB)) > len(vorB) + 60: break
                for h in F_tops(l): click(h, 'Ja')
                time.sleep(.02)
            aus(); s, m = warn(l, 120); print('   Ende:', s, m)
            check('Lauf endet, Fenster lebt', s == 'Fertig.' and l.p.poll() is None)
            A2 = dateien(l.A); check('in A nichts verloren', set(vorA) <= set(A2)); 
            st = {x for x in (l.stand() or set()) if not x.endswith('\\')}
            print('   in B:', len(dateien(echtB)), 'Stand:', len(st), '|', [z for z in l.log().splitlines() if 'ehler' in z or 'FEHLER' in z][-2:])
            check('Protokoll meldet Fehler', 'ehler' in l.log().split('===')[-1] or 'FEHLER' in l.log())
            # noch ein Lauf, waehrend B weg ist
            l.klick('Synchronisieren'); s, m = warn(l); check('Lauf ohne B: A unveraendert', dateien(l.A) == A2); print('   ', s, m, [h for h in F_tops(l)])
            # Netz wieder da
            an(echtB); rest = dateien(echtB); l.klick('Synchronisieren'); e = time.time() + 120
            while time.time() < e:
                for h in F_tops(l): print('    Frage:', uia('get', h, 'msgText').get('name', '')[:90]); click(h, 'Ja'); time.sleep(1)
                if mstatus(l.m) == 'Fertig.': break
                time.sleep(.2)
            fa, fb = dateien(l.A), dateien(echtB)
            if modus == 0: check('danach A = B, alle neuen da, Geloeschte weg', fa == fb and set(vorA) <= set(fa) and {'nurB0.txt', 'nurB1.txt'} <= set(fa) and len(fa) == len(vorA) + 2)
            if modus == 1: check('danach A = B, A unveraendert', fa == vorA == fb)
            if modus == 2: check('danach alles von A in B, A unveraendert', fa == vorA and set(fa) <= set(fb) and set(vorB) <= set(fb))
            check('keine Zwischendateien', not [f for f in fb if f.endswith('.dirtoy-tmp')])
        finally: aus()
print('ALLES OK' if ok else 'FEHLER')
sys.exit(0 if ok else 1)
