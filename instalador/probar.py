# Abre el programa instalado en la maquina de prueba, hace clics y guarda capturas.
from PIL import ImageGrab
import json, os, secrets, socket, subprocess, sys, time, pathlib
EXE = os.path.expandvars(r'%LOCALAPPDATA%\Programs\PhotoCraft PS\photocraft.exe')
CAP = pathlib.Path('capturas').resolve(); CAP.mkdir(exist_ok=True)
TOKEN = secrets.token_hex(32)

def carga():
    # La ventana de carga sola, con los pasos como se los manda el programa.
    p = subprocess.Popen([str(pathlib.Path(EXE).with_name('carga.exe'))], stdin=subprocess.PIPE)
    for i, t in enumerate(('Reading preferences\u2026', 'Loading brushes, fonts and presets\u2026')):
        p.stdin.write((t + '\n').encode()); p.stdin.flush(); time.sleep(1.5); ImageGrab.grab().save(CAP / f'0-carga-{i}.png')
    p.stdin.close(); t = time.time(); print('carga: sale con', p.wait(10), 'en', round(time.time() - t, 2), 's', flush=True)

def arranque():
    # El arranque de verdad: una captura cada 0,3 s hasta que la ventana de carga se va.
    p = subprocess.Popen([EXE, '--new-instance']); t = time.time(); hubo = False
    for i in range(40):
        ImageGrab.grab().save(CAP / f'00-arranque-{i:02}.png'); time.sleep(.3)
        esta = b'carga.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq carga.exe'], capture_output=True).stdout
        hubo |= esta
        print(f'arranque {time.time() - t:.1f} s: ventana de carga {"si" if esta else "no"}', flush=True)
        if hubo and not esta: break
        if not hubo and i > 8: break
    ImageGrab.grab().save(CAP / '00-arranque-fin.png'); p.kill(); time.sleep(2)

class App:
    def __init__(self, puerto, *archivos):
        env = dict(os.environ, PHOTOCRAFT_CONTROL_TOKEN=TOKEN)
        self.p = subprocess.Popen([EXE, '--new-instance', '--control', str(puerto), '--automation-write-root', str(CAP), *archivos], env=env)
        for _ in range(60):
            try: self.s = socket.create_connection(('127.0.0.1', puerto), 60); break
            except OSError: time.sleep(1)
        self.f = self.s.makefile('rw', encoding='utf-8', newline='\n'); self.n = 0
        self.pedir('auth', token=TOKEN); time.sleep(8)
        self.pedir('ui.resize', width=1920, height=1040); time.sleep(3)
        self.tecla('Escape')
    def pedir(self, metodo, **params):
        self.n += 1
        self.f.write(json.dumps({'id': self.n, 'method': metodo, 'params': params}) + '\n'); self.f.flush()
        r = json.loads(self.f.readline())
        print(metodo, {k: v for k, v in params.items() if k != 'token'}, '->', json.dumps(r)[:260], flush=True)
        return r
    def clic(self, x, y): self.pedir('ui.click', x=x, y=y); time.sleep(2)
    def tecla(self, k): self.pedir('ui.key', key=k); time.sleep(1.5)
    def foto(self, nombre):
        time.sleep(1); ImageGrab.grab().save(CAP / (nombre + '.png'))
    def dialogos(self):
        r = self.pedir('ui.inspect').get('result') or {}
        print('   dialogos:', json.dumps(r.get('dialogs'))[:200]); return r.get('dialogs')
    def cerrar(self): self.p.kill(); time.sleep(2)

def nuevo(a):
    r = a.pedir('ui.inspect')['result']; print('   rects:', json.dumps(r.get('rects'))[:600]); return r
carga(); arranque()
a = App(7901)
a.foto('1-inicio'); a.pedir('engine.execute' if False else 'ui.key', key='n', command=True); time.sleep(3)
r = nuevo(a); ok = bool(r.get('dialogs')); a.foto('2-dialogo')
def caja(r):
    for k, v in (r.get('rects') or {}).items():
        n = v if isinstance(v, list) else [v.get(c) for c in ('x', 'y', 'width', 'height')] if isinstance(v, dict) else None
        if n and n[2] and n[2] > 800 and 'canvas' not in k: return n
c = caja(r); print('caja', c)
x, y = (c[0], c[1]) if c else (255, 81)
for i, (n, dx, dy) in enumerate([('photo', 132, 52), ('tarjeta', 330, 160), ('mobile', 327, 52), ('print', 168, 52), ('tarjeta2', 125, 160), ('cerrar', 1112, 751)]):
    a.clic(x + dx, y + dy); a.foto(f'{3 + i}-{n}')
print('despues de cerrar:', a.dialogos())
a.pedir('ui.click', x=58, y=146); time.sleep(3); a.foto('9-new-file'); a.tecla('Escape'); a.foto('10-escape'); print('tras escape:', a.dialogos()); a.cerrar()
sys.exit(0)
b = App(7902, str(pathlib.Path('iconos/barra-256.png').resolve()))
b.foto('6-abierto')
b.pedir('ui.move', x=19, y=45); b.foto('7-encima')
b.clic(19, 45); b.foto('8-recientes'); time.sleep(10); b.foto('9-diez-segundos')
b.pedir('ui.move', x=900, y=600); b.foto('10-mover')
b.clic(39, 60); b.foto('11-volver'); b.cerrar()
print('New file abre el dialogo:', ok); sys.exit(0 if ok else 1)
