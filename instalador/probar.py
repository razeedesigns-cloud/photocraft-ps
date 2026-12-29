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
carga()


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

# ---- Capas, puntero de la mascara de recorte, Warp Text y lienzo sin barras.
class BMI(ctypes.Structure):
    _fields_ = [('n', ctypes.c_uint32), ('w', ctypes.c_int32), ('h', ctypes.c_int32), ('p', ctypes.c_uint16), ('b', ctypes.c_uint16)] + [(f'x{i}', ctypes.c_uint32) for i in range(6)]
class CI(ctypes.Structure): _fields_ = [('n', ctypes.c_uint32), ('f', ctypes.c_uint32), ('c', ctypes.c_void_p), ('x', ctypes.c_long), ('y', ctypes.c_long)]
class II(ctypes.Structure): _fields_ = [('i', ctypes.c_int), ('x', ctypes.c_uint32), ('y', ctypes.c_uint32), ('m', ctypes.c_void_p), ('c', ctypes.c_void_p)]
g32 = ctypes.windll.gdi32
for f in (u32.GetDC, g32.CreateCompatibleDC, g32.CreateCompatibleBitmap, g32.SelectObject): f.restype = ctypes.c_void_p
P = ctypes.c_void_p
def puntero():
    ci = CI(); ci.n = ctypes.sizeof(CI); u32.GetCursorInfo(ctypes.byref(ci)); puntero.f = ci.f; return ci.c
def dibujar_puntero(cual, nombre):
    dc = u32.GetDC(None); m = g32.CreateCompatibleDC(P(dc)); L = 64; bmp = g32.CreateCompatibleBitmap(P(dc), L, L); g32.SelectObject(P(m), P(bmp))
    g32.PatBlt(P(m), 0, 0, L, L, 0x00FF0062 if False else 0x00000042); fondo = g32.GetStockObject; fondo.restype = P
    u32.FillRect(P(m), (ctypes.c_long * 4)(0, 0, L, L), P(fondo(3)))
    u32.DrawIconEx(P(m), 8, 8, P(cual), 0, 0, 0, None, 3)
    h = BMI(); h.n = 40; h.w = L; h.h = -L; h.p = 1; h.b = 32; buf = ctypes.create_string_buffer(L * L * 4)
    g32.GetDIBits(P(m), P(bmp), 0, L, buf, ctypes.byref(h), 0)
    ii = II(); u32.GetIconInfo(P(cual), ctypes.byref(ii)); print('PUNTERO', nombre, 'punto activo', ii.x, ii.y, flush=True)
    Image.frombuffer('RGB', (L, L), buf.raw, 'raw', 'BGRX', 0, 1).resize((L * 6, L * 6), 0).save(CAP / f'{nombre}.png')
def retrato(w=600, h=900):
    im = Image.blend(Image.radial_gradient('L').resize((w, h)), Image.effect_mandelbrot((w, h), (-2.0, -1.6, 1.0, 1.6), 60), .4); im = Image.merge('RGB', (im, Image.eval(im, lambda v: v * 3 // 4), Image.eval(im, lambda v: 255 - v)))
    p = pathlib.Path('retrato.png').resolve(); im.save(p); return str(p)
def mover(x, y):
    u32.mouse_event(0x8001, int(x * 65536 / u32.GetSystemMetrics(0)) + 20, int(y * 65536 / u32.GetSystemMetrics(1)) + 20, 0, 0)
def recorrer(x, y0, y1, pre):
    vistos = {}
    for y in range(y0, y1, 6):
        mover(x, y); time.sleep(1.5); k = puntero()
        if k and k not in vistos: vistos[k] = y; dibujar_puntero(k, f'{pre}-{len(vistos)}-y{y}')
    print('RECORRIDO', pre, vistos, 'estado', puntero.f, flush=True); return vistos
def acomodar(h, w=1920, a=1040): u32.SetWindowPos(P(h), None, 0, 0, w, a, 4); u32.SetForegroundWindow(P(h)); time.sleep(4)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capas
import urllib.request
if os.environ.get('RUNNER_TEMP') and pathlib.Path('instalador/publicada').exists():
    inst = pathlib.Path(os.environ['RUNNER_TEMP']) / 'viejo.exe'
    urllib.request.urlretrieve('https://github.com/razeedesigns-cloud/photocraft-ps/releases/latest/download/Instalador-PhotoCraft-PS.exe', inst)
    subprocess.run([str(inst), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'])
import traceback
for n, f in enumerate((capas.probar_before, capas.probar_capas, capas.probar_estilo)):
    try: print('CAPAS RESULTADO', f.__name__, f(globals(), 7920 + n), flush=True)
    except Exception as e: print('CAPAS fallo', f.__name__, repr(e)[:300], flush=True); traceback.print_exc()
sys.exit(1)
