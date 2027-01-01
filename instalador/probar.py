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
# ---- Los errores que se corrigieron no pueden volver: el Before de Camera Raw, el orden de capas y el degradado de un archivo.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capas
def velocidad():
    # egui descarta un clic que dura mas de 0,8 s: con menos de unos cuadros por segundo no se puede medir nada con clics.
    d = App(7919, retrato()); hv = ventana('RZ Studio')[0]
    if hv: acomodar(hv)
    u32.SetCursorPos(980, 500)  # sobre la imagen: en otro lado, mover el mouse no pide cuadros nuevos
    time.sleep(6); a = d.pedir('ui.inspect')['result']['frame']; t = time.time()
    while time.time() - t < 10: u32.mouse_event(1, 1, 0, 0, 0); time.sleep(.03); u32.mouse_event(1, -1, 0, 0, 0); time.sleep(.03)
    v = (d.pedir('ui.inspect')['result']['frame'] - a) / (time.time() - t); d.cerrar(); return v
def vistas():
    # Las ventanas que no toca ninguna otra prueba: Inicio, documento nuevo, menus y dialogos de ajustes.
    d = App(7915); hv = ventana('RZ Studio')[0]
    if hv: acomodar(hv)
    time.sleep(5); d.foto('20-inicio'); d.pedir('ui.menu.invoke', id='file.new'); time.sleep(8); d.foto('21-nuevo'); d.tecla('Escape'); d.cerrar()
    d = App(7916, retrato()); hv = ventana('RZ Studio')[0]
    if hv: acomodar(hv)
    for menu in ('image.adjustments.levels', 'image.adjustments.curves', 'image.adjustments.hueSaturation', 'edit.preferences.general', 'image.imageSize'):
        r = d.pedir('ui.menu.invoke', id=menu); time.sleep(7); d.foto('22-' + menu.split('.')[-1]); d.tecla('Escape'); time.sleep(2)
        for _ in range(3):
            if d.dialogos(): tecla_so(0x1B); time.sleep(2); print('VISTAS Escape del teclado cierra', menu, not d.dialogos(), flush=True)
        for _ in range(3):
            q = d.dialogos()
            if q: d.pedir('ui.dialog.cancel', dialog=str(q[0].get('dialog') or q[0].get('id'))); time.sleep(2)
    # El panel Adjustments entero, con Color minimizado, y las ventanas nuevas de la 0.25.
    u32.SetCursorPos(1552, 99); time.sleep(1); d.pedir('ui.click', x=1552, y=99, count=2); time.sleep(4); d.foto('24-adjustments')
    for c in ('light', 'clarityDehaze', 'grain'): d.pedir('engine.execute', command='layer.newAdjustmentLayer.' + c, params={}); time.sleep(4); d.foto('25-' + c)
    d.pedir('ui.menu.invoke', id='type.matchFont'); time.sleep(6); d.foto('26-match-font'); d.tecla('Escape')
    for n, x in enumerate((97, 134, 176, 295, 333, 376, 426)): d.clic(x, 14); time.sleep(2); d.foto(f'23-menu-{n}'); d.tecla('Escape')
    d.cerrar()
if os.environ.get('VISTAS') != 'no':
    try: vistas()
    except Exception as e: print('VISTAS', repr(e), flush=True)
v = velocidad(); print('CAPAS RESULTADO cuadros por segundo', round(v, 2), flush=True)
if v < float(os.environ.get('CUADROS_MINIMOS', 3)): raise AssertionError('sin captura: maquina demasiado lenta para medir clics')
fallas = []
for n, prueba in enumerate((capas.probar_before, capas.probar_capas, capas.probar_estilo, capas.probar_degradados)):
    r = prueba(globals(), 7920 + n); print('CAPAS RESULTADO', prueba.__name__, r, flush=True)
    if not all(r.values()): fallas.append((prueba.__name__, r))

# ---- Editor de degradados: el pack en su carpeta, la ventana desde Propiedades y el panel de la herramienta.
import colorsys
d = App(7906, retrato()); time.sleep(2)
def hacer(cmd, **p): r = d.pedir('engine.execute', command=cmd, params=p); time.sleep(.6); return r
def listo(seg=20):
    # Sin placa de video la pantalla muestra el cuadro anterior: se mueve el mouse un punto para que salgan cuadros nuevos.
    p = (ctypes.c_long * 2)(); u32.GetCursorPos(p); x, y = p[0], p[1]
    for _ in range(seg // 4):
        for n in range(6): u32.SetCursorPos(x + n % 2, y); time.sleep(.6)
        d.pedir('ui.inspect')
    u32.SetCursorPos(x, y)
def tono(h, v): return '#%02x%02x%02x' % tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1, .85, v))
for n in range(75):
    h = n / 75; d.pedir('engine.execute', command='gradient.presets.new', params={'name': f'Pack {n + 1}', 'group': 'Pack de prueba', 'stops': [[0, tono(h, .1)], [.35 + .3 * (n % 3) / 3, tono(h + .12, .8)], [1, tono(h + .3, 1)]]})
hacer('layer.newAdjustmentLayer.gradientMap')
hv = ventana('RZ Studio')[0]
if hv: acomodar(hv)
listo(16); d.foto('70-propiedades')

# Esta maquina muestra un cuadro cada tanto: cada accion se hace una sola vez y se espera hasta 60 s a ver el resultado.
o = (ctypes.c_long * 2)(); u32.ClientToScreen(P(hv), o); OX, OY = o[0], o[1]
def dentro(nombre):
    for n in range(4): u32.mouse_event(1, 1 if n % 2 else -1, 0, 0, 0); time.sleep(.2)
    im = ImageGrab.grab().convert('RGB').crop((OX, OY, OX + 1910, OY + 1030)); im.save(CAP / (nombre + '.png')); return im
def colorido(im, x, y): p = im.getpixel((x - OX, y - OY)); return max(p) - min(p) > 25
def paso(que, hace, nombre, ventana_, color_):
    hace(); t = time.time(); veces = 1
    while True:
        im = dentro(nombre); r = (colorido(im, 936 + 43 + 32 * 11, 575), colorido(im, 850, 300))  # miniatura fuera de la imagen; imagen
        if r == (ventana_, color_) or time.time() - t > 100: break
        # Si aca un cuadro tarda mas de 0,8 s, egui no toma el clic: se repite, como lo haria una persona.
        if time.time() - t > 20 * veces and veces < 5: veces += 1; hace()
        d.pedir('ui.inspect'); time.sleep(1)
    print('DEGRADADO', que, 'ventana', r[0], 'color', r[1], 'en', round(time.time() - t, 1), 's, intentos', veces, flush=True); assert r == (ventana_, color_), que
# Por el canal del programa: con cuadros de mas de 0,8 s un clic del mouse no cuenta como clic.
def tocar(x, y): u32.SetCursorPos(int(x), int(y)); time.sleep(1); d.pedir('ui.click', x=int(x) - OX, y=int(y) - OY); time.sleep(2)
def barra():  # la barra del Gradient Map en Propiedades: de negro a blanco, debajo de la rueda de color
    im = ImageGrab.grab().convert('RGB')
    for y in range(600, 980):
        if max(im.getpixel((1545, y + 8))) < 30 and min(im.getpixel((1885, y + 8))) > 225 and 90 < im.getpixel((1716, y + 8))[0] < 165: return y + 12
    return 692
BARRA, OTRA = (1700, barra()), (936 + 28 + 15 + 32 * 9, 575 + 32 * 3)
paso('antes', lambda: None, '71-antes', False, False)
paso('abre', lambda: tocar(*BARRA), '71-editor', True, False)
paso('miniatura', lambda: tocar(936 + 28 + 15 + 32 * 5, 575), '72-elegido', True, True)
paso('Cancel restaura', lambda: tocar(1447, 554), '73-cancel', False, False)
paso('abre de nuevo', lambda: tocar(*BARRA), '73-otra-vez', True, False)
paso('otra miniatura', lambda: tocar(*OTRA), '74-otra', True, True)
paso('Escape restaura', lambda: d.tecla('Escape'), '74-escape', False, False)
paso('abre para el clic lento', lambda: tocar(*BARRA), '74-lento', True, False)
paso('miniatura antes del clic lento', lambda: tocar(*OTRA), '74-lento-dos', True, True)
def lento_en(x, y): u32.SetCursorPos(x, y); time.sleep(1); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(1.6); u32.mouse_event(4, 0, 0, 0, 0); time.sleep(1)
# Un clic de 1,6 s, como el que resulta de un documento pesado: antes se perdia.
paso('Cancel con clic lento', lambda: lento_en(1447, 554), '74-lento-tres', False, False)
paso('abre otra vez', lambda: tocar(*BARRA), '74-tercera', True, False)
paso('elige', lambda: tocar(*OTRA), '74-elige', True, True)
paso('OK lo deja', lambda: tocar(1447, 526), '74-ok', False, True)
tocar(1900, BARRA[1]); time.sleep(12); dentro('75-lista'); d.tecla('Escape')
d.pedir('ui.menu.invoke', id='window.panel.gradientEditor'); time.sleep(12); dentro('76-panel')
d.cerrar()

d = App(7905, retrato()); time.sleep(2)
def hacer(cmd, **p): r = d.pedir('engine.execute', command=cmd, params=p); time.sleep(.6); return r
hacer('layer.duplicate'); hacer('layer.smartObjects.convertToSmartObject'); hacer('filter.blur.gaussianBlur', radius=3)
hacer('layer.new.layer'); hacer('layer.createClippingMask')
hacer('layer.newAdjustmentLayer.curves'); hacer('layer.createClippingMask')
hacer('layer.newAdjustmentLayer.exposure', exposure=0.4); hacer('layer.createClippingMask'); time.sleep(3)
d.foto('50-capas'); hv = ventana('RZ Studio')[0] or ventana('retrato')[0]; print('ventana', hv, flush=True)
if hv: acomodar(hv); time.sleep(12); d.foto('50-capas')
def listo(seg=20):
    # Sin placa de video la pantalla muestra el cuadro anterior: se mueve el mouse un punto para que salgan cuadros nuevos.
    p = (ctypes.c_long * 2)(); u32.GetCursorPos(p); x, y = p[0], p[1]
    for _ in range(seg // 4):
        for n in range(6): u32.SetCursorPos(x + n % 2, y); time.sleep(.6)
        d.pedir('ui.inspect')
    u32.SetCursorPos(x, y)
r = hacer('type.create', x=60, y=460, text='Zona Vibes', size=90, color='#ffffff'); listo(); d.foto('54-texto')
d.pedir('ui.menu.invoke', id='type.warpText'); listo(30); dl = d.dialogos(); d.foto('55-warp-abierto')
ajustar(d, {'style': 'arcLower', 'bend': 35}); listo(); d.foto('56-warp-arc-lower')
def pista():
    # El primer control deslizante de Warp Text: una linea gris (6b6b6b) de unos 205 puntos.
    im = ImageGrab.grab().convert('RGB'); w, h = im.size; px = im.load()
    for y in range(h):
        n = 0
        for x in range(w):
            n = n + 1 if px[x, y] == (107, 107, 107) else 0
            if n == 60: return x - 59, y
lugar = pista(); print('PISTA', lugar, flush=True)
if lugar:
    x0, y0 = lugar[0] - 17, lugar[1] - 87 - 23
    def lento(x, y, hasta=None):
        u32.SetCursorPos(int(x), int(y)); time.sleep(4); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(3)
        for i in range(1, 7 if hasta else 0): u32.SetCursorPos(int(x + (hasta - x) * i / 6), int(y)); u32.mouse_event(1, 0, 0, 0, 0); time.sleep(1)
        u32.mouse_event(4, 0, 0, 0, 0); listo()
    def valor(): return ((d.pedir('ui.inspect')['result'].get('dialogs') or [{}])[0].get('fields') or {}).get('horizontalDistortion')
    for intento in range(3):
        lento(x0 + 17 + 102, y0 + 87 + 47 + 26, x0 + 17 + 150); v = valor(); print('ARRASTRE', intento, v, flush=True)
        if v: break
    assert v, 'el control deslizante no responde'
    d.foto('57-warp-arrastre'); lento(x0 + 140, y0 + 12); d.foto('58-warp-lista'); d.tecla('Escape')
    ajustar(d, {'style': 'arch', 'bend': 40}); listo(8)
di = (d.pedir('ui.inspect')['result'].get('dialogs') or [{}])[0]
d.pedir('ui.dialog.confirm', dialog=str(di.get('dialog') or di.get('id'))); listo(); quedan = d.dialogos(); d.foto('60-warp-aplicado')
assert not quedan, 'Warp Text no se cerro'
if hv:
    recorrer(330, 200, 300, '51-puntero-sin-alt')
    u32.keybd_event(0x12, 0x38, 0, 0); time.sleep(.5)
    recorrer(330, 264, 312, '52-puntero-soltar'); recorrer(330, 430, 480, '53-puntero-recortar'); d.foto('54-con-alt'); u32.keybd_event(0x12, 0x38, 2, 0)
d.cerrar()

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
assert not fallas, fallas
