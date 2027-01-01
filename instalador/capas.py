# Tres casos que fallaban: ordenar capas, el Before de Camera Raw y guardar el degradado que trae un archivo.
import json
from pathlib import Path

def armar(h, puerto, imagen):
    d = h['App'](puerto, imagen); h['time'].sleep(2)
    for _ in range(12):  # el cartel del primer arranque puede tardar en irse
        if not (d.pedir('ui.inspect').get('result') or {}).get('dialogs'): break
        d.tecla('Escape'); h['time'].sleep(2)
    def hacer(c, **p):
        r = d.pedir('engine.execute', command=c, params=p); assert r.get('ok') is not False, (c, r); return r.get('result') or {}
    return d, hacer

def probar_capas(h, puerto):
    # Con fondo y un grupo abierto se arrastra con el mouse de Windows y se mira el documento, no la pantalla.
    globals().update({k: h[k] for k in ('Image', 'u32', 'ctypes', 'P', 'time', 'ventana', 'acomodar', 'CAP')})
    f = Path('tira.png').resolve(); Image.new('RGB', (900, 300), (40, 90, 160)).save(f)
    d, hacer = armar(h, puerto, str(f))
    def nueva(n): return hacer('layer.new.layer', name=n)['layer']
    def grupo(n): return hacer('layer.new.group', name=n)['layer']
    ids = {'C': nueva('C'), 'B': nueva('B'), 'G': grupo('G')}
    for n in range(1, 7): ids[f'g{n}'] = nueva(f'g{n}'); hacer('layer.moveTo', layer=ids[f'g{n}'], target=ids['G'], position='into')
    ids['E'] = grupo('E'); hacer('layer.moveTo', layer=ids['E'], target=ids['G'], position='above')
    ids['A'] = nueva('A'); hacer('layer.moveTo', layer=ids['A'], target=ids['E'], position='above')
    hv = ventana('RZ Studio')[0]; acomodar(hv); o = (ctypes.c_long * 2)(); u32.ClientToScreen(P(hv), o); OX, OY = o[0], o[1]
    por_id = {v: k for k, v in ids.items()}
    def orden():  # de arriba hacia abajo: nombre, o (grupo, lo que tiene adentro)
        def nivel(l): return [(x['name'], nivel(x.get('children') or x.get('layers') or [])) if x['name'] in 'GE' else x['name'] for x in l]
        return nivel(hacer('document.inspect')['layers'])
    def lugares():  # alto de cada fila: 37 una capa, 22.5 un grupo
        y, r = 205, {}
        def nivel(l):
            nonlocal y
            for x in l:
                n, alto = (x, 37) if isinstance(x, str) else (x[0], 22.5); r[n] = (y, y + alto); y += alto
                if not isinstance(x, str): nivel(x[1])
        nivel(orden()); return r
    def activa(): return por_id.get(hacer('document.inspect').get('activeLayer'), 'Background')
    def confirmar(n): a, b = lugares()[n]; d.pedir('ui.click', x=230, y=(a + b) / 2); time.sleep(1.2); assert activa() == n, ('fila corrida', n, activa())
    def arrastrar(y, hasta):
        u32.SetCursorPos(OX + 230, OY + int(y)); time.sleep(1); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(.6)
        for i in range(1, 11): u32.SetCursorPos(OX + 230 + i % 2, OY + int(y + (hasta - y) * i / 10)); time.sleep(.25)
        time.sleep(1.5); u32.mouse_event(4, 0, 0, 0, 0); time.sleep(2.5)
    medio = lambda n: sum(lugares()[n]) / 2; res = {}; top = lambda o: [x if isinstance(x, str) else x[0] for x in o]
    def caso(que, y, hasta, bien):
        arrastrar(y, hasta); o = orden(); res[que] = bool(bien(o)); print('CAPAS', que, 'BIEN' if res[que] else 'MAL', o, flush=True)
    print('CAPAS inicio', orden(), flush=True); confirmar('A'); confirmar('g3'); confirmar('B')
    caso('A entre B y C', medio('A'), lugares()['C'][0] + 3, lambda o: top(o)[-4:] == ['B', 'A', 'C', 'Background'])
    caso('A al grupo vacio', medio('A'), medio('E'), lambda o: ('E', ['A']) in o)
    caso('g3 fuera, sobre el fondo', medio('g3'), lugares()['Background'][0] + 3, lambda o: top(o)[-2:] == ['g3', 'Background'])
    caso('nada queda debajo del fondo', medio('B'), lugares()['Background'][1] + 60, lambda o: top(o)[-1] == 'Background' and 'B' in top(o))
    d.pedir('ui.screenshot', path=str(CAP / '81-capas-fin.png')); d.cerrar(); return res

def probar_before(h, puerto):
    # Camera Raw dos veces con el documento cambiado en el medio: Before tiene que ser el documento de ahora.
    globals().update({k: h[k] for k in ('Image', 'ImageGrab', 'u32', 'ctypes', 'P', 'time', 'ventana', 'cliente', 'ajustar', 'CAP')})
    f = Path('naranja.png').resolve(); Image.new('RGB', (600, 500), (230, 110, 30)).save(f); d, hacer = armar(h, puerto, str(f)); res = {}
    for vez, quiero in (('primera', (230, 110, 30)), ('segunda', (25, 145, 225))):
        r = d.pedir('ui.menu.invoke', id='filter.cameraRaw'); w = None
        for _ in range(45):
            time.sleep(1); w = ventana('RAW Develop')[0]
            if w: break
        assert w, ('no abrio Camera Raw', vez); time.sleep(4)
        u32.SetWindowPos(P(w), None, 0, 0, 1300, 800, 4); u32.SetForegroundWindow(P(w)); time.sleep(3); ajustar(d, {'compare': True, 'exposure': 1.5})
        x0, y0, an, al = cliente(w); punto = (x0 + (an - 310) // 4, y0 + 39 + (al - 39 - 100) // 2); visto = None
        for _ in range(20):
            for n in range(4): u32.SetCursorPos(punto[0] + n, punto[1]); time.sleep(.5)
            visto = ImageGrab.grab().convert('RGB').getpixel((punto[0] + 40, punto[1]))
            if all(abs(a - b) < 14 for a, b in zip(visto, quiero)): break
        res[vez] = all(abs(a - b) < 14 for a, b in zip(visto, quiero)); print('BEFORE', vez, 'BIEN' if res[vez] else 'MAL', visto, 'esperado', quiero, flush=True)
        ImageGrab.grab().save(CAP / f'85-before-{vez}.png')
        i = (d.pedir('ui.inspect')['result'].get('dialogs') or [{}])[0]; d.pedir('ui.dialog.cancel', dialog=str(i.get('dialog') or i.get('id'))); time.sleep(4)
        for _ in range(20):
            if not (d.pedir('ui.inspect').get('result') or {}).get('dialogs') and not ventana('RAW Develop')[0]: break
            time.sleep(1)
        if vez == 'primera': hacer('image.adjustments.invert'); time.sleep(1)
    d.cerrar(); return res

def probar_estilo(h, puerto):
    # El degradado de un Layer Style: clic en la barra, New, y tiene que quedar en My Gradients. La capa esta oculta para que nada mas tenga esos colores.
    globals().update({k: h[k] for k in ('Image', 'u32', 'ctypes', 'P', 'time', 'ventana', 'acomodar', 'CAP')})
    f = Path('tira.png').resolve(); Image.new('RGB', (900, 300), (90, 90, 90)).save(f); d, hacer = armar(h, puerto, str(f))
    capa = hacer('layer.new.layer', name='Dorado')['layer']; tonos = [[0, '#c8a03c'], [.3, '#4a2e12'], [.6, '#f4e6a8'], [1, '#30c0d0']]
    hacer('layer.layerStyle.gradientOverlay', layer=capa, stops=tonos, method='perceptual')
    hv = ventana('RZ Studio')[0]; acomodar(hv); o = (ctypes.c_long * 2)(); u32.ClientToScreen(P(hv), o); OX, OY = o[0], o[1]
    from PIL import ImageGrab
    cerca = lambda p, q: all(abs(m - n) < 9 for m, n in zip(p, q))
    def buscar(ancho):
        # La muestra con los cuatro colores del degradado: unos 29 puntos en el Layer Style, 416 en el Gradient Editor.
        for n in range(4): u32.mouse_event(1, 1 if n % 2 else -1, 0, 0, 0); time.sleep(.2)
        im = ImageGrab.grab().convert('RGB').crop((OX, OY, OX + 1900, OY + 1000)); px = im.load()
        if ancho < 100:  # la muestra chica: del dorado al celeste en pocos puntos
            for y in range(80, 920, 4):
                for x in range(640, 1300):
                    if all(abs(m - n) < 34 for m, n in zip(px[x, y], (190, 150, 56))) and px[x, y][0] > px[x, y][2] + 80 and any(cerca(px[x + k, y], (73, 197, 203)) or cerca(px[x + k, y], (48, 192, 208)) for k in range(20, 40)): return im, (x, y)
            return im, None
        for y in range(80, 920, 4):
            for x in range(440, 1300):
                if cerca(px[x, y], (200, 160, 60)) and not cerca(px[x - 2, y], (200, 160, 60)):
                    if any(cerca(px[x + ancho + k, y], (48, 192, 208)) and not cerca(px[x + ancho + k + 5, y], (48, 192, 208)) for k in (-3, -1, 0, 1, 3)): return im, (x, y)
        return im, None
    def esperar(ancho, nombre, seg=60):
        t = time.time()
        while True:
            im, lugar = buscar(ancho)
            if lugar or time.time() - t > seg: im.save(CAP / (nombre + '.png')); print('ESTILO', nombre, lugar, round(time.time() - t, 1), flush=True); return lugar
            d.pedir('ui.inspect'); time.sleep(1)
    # Por el canal del programa: con cuadros de mas de 0,8 s un clic del mouse no cuenta como clic.
    def tocar(x, y): u32.SetCursorPos(OX + int(x), OY + int(y)); time.sleep(1); d.pedir('ui.click', x=int(x), y=int(y)); time.sleep(3)
    d.pedir('ui.dialog.open', kind='layerStyle', effect='gradientOverlay'); barra = esperar(29, '90-estilo'); res = {'barra': bool(barra)}
    if not barra: d.cerrar(); return res
    # Si aca un cuadro tarda mas de 0,8 s, egui no toma el clic: se repite, como lo haria una persona.
    for vez in range(5):
        tocar(barra[0] + 14, barra[1] + 4); editor = esperar(416, '91-editor', 20)
        if editor: print('ESTILO abre al intento', vez + 1, flush=True); break
    res['editor'] = bool(editor)
    if not editor: d.cerrar(); return res
    # El nombre se escribe y New guarda; despues se cierran las dos ventanas con Escape.
    d.pedir('ui.type', text='Dorado del archivo'); time.sleep(8); buscar(416)[0].save(CAP / '92-nombre.png')
    tocar(editor[0] + 385, editor[1] - 102); time.sleep(8); buscar(416)[0].save(CAP / '93-guardado.png')
    for _ in range(4):
        if not d.pedir('ui.inspect')['result'].get('dialogs'): break
        d.tecla('Escape'); time.sleep(2)
    lista = [x for x in hacer('gradient.presets.list')['groups'] if x['name'] == 'My Gradients']; print('ESTILO guardado', json.dumps(lista)[:600], flush=True)
    hay = lista and lista[0]['presets'] or [{}]; res['nombre'] = hay[-1].get('name') == 'Dorado del archivo'
    puntos = [[round(t, 2), c] for t, c in hay[-1].get('stops', [])]; res['colores'] = puntos == [[float(t), c] for t, c in tonos]
    time.sleep(6); d.cerrar(); d, hacer = armar(h, puerto + 40, str(f))
    res['sigue al reabrir'] = any(x['name'] == 'My Gradients' and any(q['name'] == 'Dorado del archivo' for q in x['presets']) for x in hacer('gradient.presets.list')['groups'])
    d.cerrar(); return res

def probar_degradados(h, puerto):
    # Clic derecho con la herramienta Degradado: el panel se abre en el puntero, y cada degradado se puede eliminar.
    globals().update({k: h[k] for k in ('Image', 'u32', 'ctypes', 'P', 'time', 'ventana', 'acomodar', 'CAP')})
    from PIL import ImageGrab
    f = Path('gris.png').resolve(); Image.new('RGB', (1400, 900), (90, 90, 90)).save(f); d, hacer = armar(h, puerto, str(f)); res = {}
    colores = {'Magenta': (255, 0, 160), 'Verde': (0, 230, 90), 'Celeste': (0, 190, 255)}
    for n, (r, g, b) in colores.items(): hacer('gradient.presets.new', name=n, group='Prueba', stops=[[0, f'#{r:02x}{g:02x}{b:02x}'], [1, f'#{r:02x}{g:02x}{b:02x}']])
    d.pedir('ui.set', tool='gradient'); hv = ventana('RZ Studio')[0]; acomodar(hv); o = (ctypes.c_long * 2)(); u32.ClientToScreen(P(hv), o); OX, OY = o[0], o[1]
    def quedan(): return [q['name'] for x in hacer('gradient.presets.list')['groups'] if x['name'] == 'Prueba' for q in x['presets']]
    def dialogo(): return bool(d.pedir('ui.inspect')['result'].get('dialogs'))
    def mirar():  # donde esta cada color liso, un cuadrado de 30 puntos
        for n in range(4): u32.mouse_event(1, 1 if n % 2 else -1, 0, 0, 0); time.sleep(.15)
        im = ImageGrab.grab().convert('RGB').crop((OX, OY, OX + 1900, OY + 1000)); px = im.load(); v = {}
        for y in range(100, 960, 6):
            for x in range(430, 1500, 6):
                for n, c in colores.items():
                    if n not in v and all(abs(a - b) < 12 for a, b in zip(px[x, y], c)) and all(abs(a - b) < 12 for a, b in zip(px[x + 12, y + 12], c)): v[n] = (x + 8, y + 8)
        return im, v
    def esperar(que, bien, nombre, seg=60):
        t = time.time()
        while True:
            im, v = mirar(); ok = bien(v)
            if ok or time.time() - t > seg: im.save(CAP / (nombre + '.png')); print('DEGRADADOS', que, 'BIEN' if ok else 'MAL', v, round(time.time() - t, 1), flush=True); return v, bool(ok)
            d.pedir('ui.inspect'); time.sleep(1)
    def derecho(x, y): u32.SetCursorPos(OX + int(x), OY + int(y)); time.sleep(1); u32.mouse_event(8, 0, 0, 0, 0); time.sleep(.4); u32.mouse_event(16, 0, 0, 0, 0); time.sleep(3)
    def abrir(nombre, x, y):
        for vez in range(4):
            derecho(x, y); v, ok = esperar(f'panel {nombre} intento {vez + 1}', lambda v: len(v) >= len(quedan()), '95-panel-' + nombre, 20)
            if ok: return v
        return {}
    def eliminar(v, cual, nombre, bajar=5):  # menu del degradado: la quinta fila es Delete (Append, Import, Export, Rename, Delete)
        for vez in range(4):
            derecho(*v[cual]); time.sleep(2); mirar()[0].save(CAP / f'96-menu-{nombre}.png')
            for _ in range(bajar): d.tecla('ArrowDown')
            mirar()[0].save(CAP / f'97-fila-{nombre}.png'); d.tecla('Enter')
            for _ in range(10):
                if dialogo(): print('DEGRADADOS pregunta', nombre, 'al intento', vez + 1, flush=True); time.sleep(3); mirar()[0].save(CAP / f'98-pregunta-{nombre}.png'); return True
                time.sleep(1)
            d.tecla('Escape')
        return False
    def responder(metodo):
        i = d.pedir('ui.inspect')['result']['dialogs'][0]; r = d.pedir(metodo, dialog=str(i.get('dialog') or i.get('id'))); print('DEGRADADOS', metodo, r.get('ok'), r.get('error'), (d.pedir('ui.inspect')['result'].get('status')), flush=True); time.sleep(3); return r
    v = abrir('imagen', 800, 400); res['panel en el puntero'] = bool(v) and all(790 < x < 1180 and 390 < y < 760 for x, y in v.values())
    if not v: d.cerrar(); return res
    res['menu'] = eliminar(v, 'Magenta', 'cancelar')
    if not res['menu']: d.cerrar(); return res
    responder('ui.dialog.cancel'); res['cancelar no borra'] = quedan() == list(colores)
    v, sigue = esperar('panel despues de cancelar', lambda v: len(v) == 3, '99-tras-cancelar', 15)
    v = v if sigue else abrir('otra-vez', 800, 400); res['menu otra vez'] = bool(v) and eliminar(v, 'Magenta', 'borrar')
    if not res['menu otra vez']: d.cerrar(); return res
    responder('ui.dialog.confirm'); print('DEGRADADOS quedan', quedan(), flush=True); res['borra el elegido'] = quedan() == ['Verde', 'Celeste']
    res['desaparece de la lista'] = esperar('lista al dia', lambda v: 'Magenta' not in v, '99-tras-borrar', 30)[1]
    # Cambiar el nombre (cuarta fila), llevarlo a un grupo nuevo (la ultima) y borrar la carpeta entera (quinta fila de la carpeta).
    def poner(cual, bajar, nombre, foto):
        v = mirar()[1]; v = v if cual in v else abrir(foto, 800, 400)
        if cual not in v or not eliminar(v, cual, foto, bajar): return False
        i = d.pedir('ui.inspect')['result']['dialogs'][0]; r = d.pedir('ui.dialog.set', dialog=str(i.get('dialog') or i.get('id')), field='name', value=nombre); print('DEGRADADOS nombre', nombre, r.get('ok'), r.get('error'), flush=True); responder('ui.dialog.confirm'); return True
    res['cambia el nombre'] = poner('Verde', 4, 'Verde nuevo', 'renombrar') and quedan() == ['Verde nuevo', 'Celeste']
    res['grupo nuevo'] = poner('Celeste', 7, 'Aparte', 'grupo') and quedan() == ['Verde nuevo'] and any(x['name'] == 'Aparte' and [q['name'] for q in x['presets']] == ['Celeste'] for x in hacer('gradient.presets.list')['groups'])
    v = mirar()[1]; v = v if 'Celeste' in v else abrir('carpeta', 800, 400)
    if 'Celeste' in v:  # la carpeta esta 30 puntos arriba de su primer degradado
        x, y = v['Celeste']
        if eliminar({'carpeta': (x + 60, y - 32)}, 'carpeta', 'carpeta'): responder('ui.dialog.confirm')
    grupos = [x['name'] for x in hacer('gradient.presets.list')['groups']]; print('DEGRADADOS grupos', grupos, flush=True); res['borra la carpeta'] = 'Aparte' not in grupos and 'Prueba' in grupos
    # Con una capa de relleno degradado elegida tambien se abre, encima de sus controles.
    for _ in range(3): d.tecla('Escape')
    hacer('gradient.fill.create', **{'from': [300, 450], 'to': [1100, 450]}); time.sleep(3); res['panel con capa de degradado'] = bool(abrir('capa', 700, 300))
    time.sleep(6); d.cerrar(); d, hacer = armar(h, puerto + 40, str(f)); res['sigue borrado al reabrir'] = quedan() == ['Verde nuevo']; d.cerrar(); return res
