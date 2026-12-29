# Orden de capas: con fondo y un grupo abierto se arrastra con el mouse de Windows y se mira el documento, no la pantalla.
def probar_capas(App, puerto, h):
    globals().update(h); import json, time
    im = Image.new('RGB', (900, 300), (40, 90, 160)); f = pathlib.Path('tira.png').resolve(); im.save(f)
    d = App(puerto, str(f)); time.sleep(2)
    def hacer(c, **p):
        r = d.pedir('engine.execute', command=c, params=p); assert r.get('ok') is not False, (c, r); return r.get('result') or {}
    def nueva(n): r = hacer('layer.new.layer', name=n); return r['layer']
    def grupo(n): r = hacer('layer.new.group', name=n); return r['layer']
    ids = {'C': nueva('C'), 'B': nueva('B'), 'G': grupo('G')}
    for n in range(1, 7): ids[f'g{n}'] = nueva(f'g{n}'); hacer('layer.moveTo', layer=ids[f'g{n}'], target=ids['G'], position='into')
    ids['E'] = grupo('E'); hacer('layer.moveTo', layer=ids['E'], target=ids['G'], position='above')
    ids['A'] = nueva('A'); hacer('layer.moveTo', layer=ids['A'], target=ids['E'], position='above')
    hv = ventana('RZ Studio')[0]; acomodar(hv); o = (ctypes.c_long * 2)(); u32.ClientToScreen(P(hv), o); OX, OY = o[0], o[1]
    def doc(): return hacer('document.inspect')
    print('CAPAS documento', json.dumps(doc())[:1500], flush=True)
    def arbol(l): return [(x['name'], arbol(x.get('children') or x.get('layers') or [])) for x in reversed(l)]
    def orden(): return arbol(doc()['layers'])
    print('CAPAS orden', orden(), flush=True)
    por_id = {v: k for k, v in ids.items()}
    def activa(): x = doc(); return por_id.get(x.get('activeLayer') or x.get('active_layer') or x.get('active'), 'Background')
    def filas():
        y0, v = 190, {}
        for y in range(y0, 860, 10): d.pedir('ui.click', x=230, y=y); time.sleep(.45); v.setdefault(activa(), []).append(y)
        r = {n: (min(l), max(l)) for n, l in v.items()}; print('CAPAS filas', r, flush=True); return r
    def arrastrar(y, hasta):
        u32.SetCursorPos(OX + 230, OY + int(y)); time.sleep(1); u32.mouse_event(2, 0, 0, 0, 0); time.sleep(.6)
        for i in range(1, 11): u32.SetCursorPos(OX + 230 + i % 2, OY + int(y + (hasta - y) * i / 10)); time.sleep(.25)
        time.sleep(1.5); u32.mouse_event(4, 0, 0, 0, 0); time.sleep(2)
    d.foto('80-capas'); d.pedir('ui.screenshot', path=str(CAP / '80-capas-dentro.png'))
    f = filas(); medio = lambda n: sum(f[n]) / 2; res = {}
    def caso(que, y, hasta, espera):
        arrastrar(y, hasta); o = [n if not h else (n, [x for x, _ in h]) for n, h in orden()]; bien = espera(o)
        res[que] = bien; print('CAPAS', que, 'BIEN' if bien else 'MAL', o, flush=True)
    top = lambda o: [x if isinstance(x, str) else x[0] for x in o]
    caso('A entre B y C', medio('A'), f['C'][0] + 2, lambda o: top(o)[-4:] == ['B', 'A', 'C', 'Background'])
    f = filas(); caso('A al grupo vacio', medio('A'), medio('E'), lambda o: ('E', ['A']) in o)
    f = filas(); caso('g3 fuera, sobre el fondo', medio('g3'), f['Background'][0] + 2, lambda o: top(o)[-2:] == ['g3', 'Background'])
    f = filas(); caso('B debajo del fondo se rechaza', medio('B'), f['Background'][1] + 60, lambda o: top(o)[-1] == 'Background')
    d.pedir('ui.screenshot', path=str(CAP / '81-capas-fin.png')); d.cerrar(); return res
