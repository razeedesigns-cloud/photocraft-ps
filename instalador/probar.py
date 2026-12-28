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
        self.p = subprocess.Popen([EXE, '--new-instance', '--control', str(puerto), '--automation-write-root', str(CAP), *archivos], env=env, stderr=subprocess.STDOUT)
        for _ in range(60):
            try: self.s = socket.create_connection(('127.0.0.1', puerto), 60); break
            except OSError: time.sleep(1)
        self.f = self.s.makefile('rw', encoding='utf-8', newline='\n'); self.n = 0; self.puerto = puerto
        self.pedir('auth', token=TOKEN); time.sleep(8)
        self.pedir('ui.resize', width=1920, height=1040); time.sleep(3)
        self.tecla('Escape')
    def pedir(self, metodo, **params):
        t = time.time()
        for intento in range(3):
            self.n += 1
            try:
                self.f.write(json.dumps({'id': self.n, 'method': metodo, 'params': params}) + '\n'); self.f.flush()
                r = json.loads(self.f.readline()); break
            except (OSError, ValueError) as e:
                print('RECONECTAR', metodo, repr(e), 'sigue viva:', self.p.poll() is None, round(time.time() - t, 1), flush=True)
                if intento == 2: raise
                self.s = socket.create_connection(('127.0.0.1', self.puerto), 60); self.f = self.s.makefile('rw', encoding='utf-8', newline='\n')
                self.f.write(json.dumps({'id': 0, 'method': 'auth', 'params': {'token': TOKEN}}) + '\n'); self.f.flush(); self.f.readline()
        if time.time() - t > 3: print('LENTA', metodo, round(time.time() - t, 1), flush=True)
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
b = App(7902, str(pathlib.Path('iconos/barra-256.png').resolve()))
b.foto('16-abierto')
b.pedir('ui.move', x=19, y=45); b.foto('17-encima')
b.clic(19, 45); b.foto('18-recientes'); time.sleep(10); b.foto('19-diez-segundos')
b.pedir('ui.move', x=900, y=600); b.foto('20-mover')
b.clic(39, 60); b.foto('21-volver'); b.cerrar()


# ---- Filtro RAW: una foto inventada grande, la ventana, el raton y las teclas del sistema.
import ctypes
from PIL import Image, ImageFilter, ImageDraw
u32 = ctypes.windll.user32
def foto_grande(w=3600, h=2400):
    r = Image.radial_gradient('L').resize((w, h)); g = Image.linear_gradient('L').resize((w, h)); m = Image.effect_mandelbrot((w, h), (-2.0, -1.3, 1.0, 1.3), 60)
    im = Image.merge('RGB', (Image.blend(r, m, .45), Image.blend(g, m, .35), Image.blend(Image.eval(r, lambda v: 255 - v), g, .5)))
    d = ImageDraw.Draw(im)
    for i in range(12): d.ellipse((200 + i * 270, 300 + (i % 4) * 420, 400 + i * 270, 500 + (i % 4) * 420), fill=((i * 53) % 256, (i * 91) % 256, (i * 137) % 256))
    for i in range(0, w, 24): d.line((i, h - 260, i + 12, h - 40), fill=(240, 240, 240), width=2)
    a = Image.new('L', (w, h), 0); ImageDraw.Draw(a).rounded_rectangle((120, 90, w - 120, h - 90), 260, fill=255); im.putalpha(a)
    p = pathlib.Path('foto-de-prueba.png').resolve(); im.save(p, compress_level=1); return str(p)
def ventana(titulo):
    hallada = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def ver(h, _):
        b = ctypes.create_unicode_buffer(200); u32.GetWindowTextW(ctypes.c_void_p(h), b, 200)
        if u32.IsWindowVisible(ctypes.c_void_p(h)) and titulo in b.value: hallada.append((h, b.value))
        return True
    u32.EnumWindows(CB(ver), 0); return hallada[0] if hallada else (None, None)
def cliente(h):
    class R(ctypes.Structure): _fields_ = [(c, ctypes.c_long) for c in 'abcd']
    class P(ctypes.Structure): _fields_ = [(c, ctypes.c_long) for c in 'xy']
    r, o = R(), P(); u32.GetClientRect(ctypes.c_void_p(h), ctypes.byref(r)); u32.ClientToScreen(ctypes.c_void_p(h), ctypes.byref(o)); return o.x, o.y, r.c, r.d
def raton(x, y, hasta=None):
    u32.SetCursorPos(int(x), int(y)); time.sleep(.25); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(.15)
    if hasta:
        for i in range(1, 13):
            u32.SetCursorPos(int(x + (hasta - x) * i / 12), int(y)); u32.mouse_event(1, 0, 0, 0, 0); time.sleep(.04)
    u32.mouse_event(4, 0, 0, 0, 0); time.sleep(.6)
def tecla_so(vk): u32.keybd_event(vk, u32.MapVirtualKeyW(vk, 0), 0, 0); time.sleep(.08); u32.keybd_event(vk, u32.MapVirtualKeyW(vk, 0), 2, 0); time.sleep(1)
def ajustar(c, campos):
    d = (c.pedir('ui.inspect')['result'].get('dialogs') or [{}])[0]
    for k, v in campos.items(): c.pedir('ui.dialog.set', dialog=str(d.get('dialog') or d.get('id')), field=k, value=v)
u32.SetProcessDPIAware()
c = App(7903, foto_grande()); time.sleep(3)
c.pedir('ui.menu.invoke', id='filter.cameraRaw'); time.sleep(6); c.dialogos()
h, titulo = ventana('RAW Develop'); print('ventana RAW:', h, titulo, flush=True)
if h:
    u32.SetWindowPos(ctypes.c_void_p(h), None, 0, 0, 1900, 1040, 4); u32.SetForegroundWindow(ctypes.c_void_p(h)); time.sleep(3)
    x0, y0, w, a = cliente(h); print('cliente', x0, y0, w, a, flush=True)
    c.foto('30-raw')
    ajustar(c, {'exposure': 0.6, 'contrast': 25, 'shadows': 30, 'vibrance': 35, 'clarity': 20}); time.sleep(6); c.foto('31-raw-ajustes')
    col = x0 + w - 309
    raton(col + 150, y0 + 38 + 149 + 78 + 40 + 23.5, col + 190); time.sleep(3); c.foto('32-raw-arrastre')
    tecla_so(0x51); time.sleep(3); c.foto('33-raw-Q')
    tecla_so(0x51); time.sleep(2); c.foto('34-raw-Q-otra-vez')
    ajustar(c, {'compare': True}); time.sleep(3); c.foto('35-raw-comparar')
    ajustar(c, {'view': 100}); time.sleep(6); c.foto('36-raw-comparar-100')
    ajustar(c, {'compare': False, 'view': 'fit'}); time.sleep(2)
c.cerrar()

# Las secciones, en una ventana chica y con pausas largas: esta maquina dibuja sin placa de video.
c = App(7904, foto_grande(900, 600)); time.sleep(3)
c.pedir('ui.menu.invoke', id='filter.cameraRaw'); time.sleep(5); h, titulo = ventana('RAW Develop')
if h:
    u32.SetWindowPos(ctypes.c_void_p(h), None, 0, 0, 900, 1040, 4); u32.SetForegroundWindow(ctypes.c_void_p(h)); time.sleep(6)
    x0, y0, w, a = cliente(h); X = x0 + w - 242; arriba = y0 + 39 + 149
    def toque(x, y):
        u32.SetCursorPos(int(x), int(y)); time.sleep(2.5); u32.mouse_event(2, 0, 0, 0, 0); u32.mouse_event(4, 0, 0, 0, 0); time.sleep(4); c.pedir('ui.inspect')
    def cabeza(y): toque(X, arriba + y)
    def estado(que):
        d = (c.pedir('ui.inspect')['result'].get('dialogs') or [{}])[0]; d = d.get('fields', d)
        print('ESTADO', que, {k: d.get(k) for k in ('sections', 'compare', 'shadows', 'whites', 'exposure', 'saturation')} if 'sections' in d else list(d)[:12], flush=True)
    estado('abierta'); c.foto('40-todo')
    def apretar(x, y, t=.12):
        u32.SetCursorPos(int(x), int(y)); time.sleep(2.5); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(t); u32.mouse_event(4, 0, 0, 0, 0); time.sleep(3.5)
    for n, y in (('effects cerrar', 543), ('color cerrar', 342), ('light cerrar', 100), ('light abrir', 100), ('light cerrar', 100), ('light abrir', 100)):
        apretar(X, arriba + y); estado(n)
    c.foto('41-titulos')
    for t in (.12, 0, 0): apretar(x0 + w - 309 - 31, y0 + a - 59 - 20, t); estado('boton comparar')
    c.foto('47-boton')
    def abrir(*n): ajustar(c, {'sections': list(n)}); time.sleep(2); u32.SetCursorPos(int(x0 + 200), int(y0 + 300)); time.sleep(1); u32.SetCursorPos(int(x0 + 220), int(y0 + 300)); time.sleep(4)
    abrir('detail', 'sharpen_amount', 'noise_luminance', 'noise_color', 'calibration'); c.foto('44-detalle')
    # Ventana minima, para que cada cuadro salga rapido.
    t = time.time(); u32.SetWindowPos(ctypes.c_void_p(h), None, 0, 0, 640, 480, 4); print('ESTADO achicar tardo', round(time.time() - t, 1), 'colgada:', u32.IsHungAppWindow(ctypes.c_void_p(h)), flush=True); time.sleep(6); x0, y0, w, a = cliente(h); X = x0 + w - 242; arriba = y0 + 39 + 149
    for n in range(4): apretar(X, arriba + 100); estado('light chica ' + str(n))
    for n in range(4): apretar(x0 + w - 309 + 187, arriba + 19); estado('B&W ' + str(n))
# OK aplica el filtro y cierra: si no, no se publica.
if h:
    u32.SetWindowPos(ctypes.c_void_p(h), None, 0, 0, 900, 1040, 4); time.sleep(5); x0, y0, w, a = cliente(h)
    ajustar(c, {'compare': False, 'saturation': -100, 'exposure': 1.0}); time.sleep(4)
    for _ in range(4):
        if not c.dialogos(): break
        apretar(x0 + w - 146, y0 + a - 28, 0)
    time.sleep(5); abiertos = c.dialogos(); c.foto('48-aplicado'); print('ESTADO OK aplicado:', not abiertos, flush=True)
    assert not abiertos, 'OK no cerro la ventana'
c.cerrar()
