# Abre el programa instalado en la maquina de prueba, hace clics y guarda capturas.
from PIL import ImageGrab
import json, os, secrets, socket, subprocess, sys, time, pathlib
EXE = os.path.expandvars(r'%LOCALAPPDATA%\Programs\PhotoCraft PS\photocraft.exe')
CAP = pathlib.Path('capturas').resolve(); CAP.mkdir(exist_ok=True)
TOKEN = secrets.token_hex(32)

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

a = App(7901)
a.foto('1-inicio'); a.clic(58, 146); ok = bool(a.dialogos()); a.foto('2-new-file')
a.clic(702, 178); a.foto('3-mobile'); a.clic(506, 178); a.clic(700, 300); a.foto('4-photo-elegida')
a.tecla('Escape'); a.clic(1887, 60); a.foto('5-lupa'); a.cerrar()
b = App(7902, str(pathlib.Path('iconos/barra-256.png').resolve()))
b.foto('6-abierto')
b.pedir('ui.move', x=19, y=45); b.foto('7-encima')
b.clic(19, 45); b.foto('8-recientes'); time.sleep(10); b.foto('9-diez-segundos')
b.pedir('ui.move', x=900, y=600); b.foto('10-mover')
b.clic(39, 60); b.foto('11-volver'); b.cerrar()
print('New file abre el dialogo:', ok); sys.exit(0 if ok else 1)
