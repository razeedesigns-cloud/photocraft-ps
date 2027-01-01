# Lo ya compilado se aprovecha solo si sus archivos no cambiaron. Cargo mira fechas, y una copia recien bajada las trae
# todas nuevas: a cada archivo igual al de la vez anterior se le pone una fecha vieja, y de la biblioteca de interfaz,
# que Cargo toma por fija, se descartan las partes que cambiaron.
import hashlib, json, os, re, subprocess, sys
from pathlib import Path
modo, src, libs, i18n, guardado = sys.argv[1], *map(Path, sys.argv[2:6])
def lista(d): return [x for x in subprocess.run(['git', '-C', str(d), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], capture_output=True, check=True).stdout.decode().split('\0') if x and (d / x).is_file()]
archivos = {(n, x): d / x for n, d in (('src', src), ('libs', libs), ('i18n', i18n)) for x in lista(d)}
huella = {f'{n}/{x}': hashlib.sha256(p.read_bytes()).hexdigest() for (n, x), p in archivos.items()}
if modo == 'guardar': guardado.write_text(json.dumps(huella)); sys.exit()
antes = json.loads(guardado.read_text()) if guardado.exists() else {}
VIEJA = 1577836800; distintos = {k for k in huella.keys() | antes.keys() if huella.get(k) != antes.get(k)}
if antes:
    sucias = {str(Path(k).parent.as_posix()) for k in distintos}; sucias |= {str(q.as_posix()) for s in list(sucias) for q in Path(s).parents}
    for (n, x), p in archivos.items():
        if f'{n}/{x}' not in distintos: os.utime(p, (VIEJA, VIEJA))
    for n, d in (('src', src), ('libs', libs), ('i18n', i18n)):
        for raiz, carpetas, _ in os.walk(d):
            carpetas[:] = [c for c in carpetas if c not in ('.git', 'target')]
            r = Path(raiz).relative_to(d).as_posix()
            if (n if r == '.' else f'{n}/{r}') not in sucias: os.utime(raiz, (VIEJA, VIEJA))
nombres = set()
for toml in libs.glob('crates/*/Cargo.toml'):
    carpeta = 'libs/' + toml.parent.relative_to(libs).as_posix() + '/'
    if not antes or any(k.startswith(carpeta) for k in distintos): nombres.add(re.search(r'^name\s*=\s*"([^"]+)"', toml.read_text(encoding='utf-8'), re.M)[1])
print('archivos', len(huella), 'distintos', len(distintos) if antes else 'sin datos de antes', 'partes de la biblioteca a rehacer', len(nombres))
usados = {p['name'] for p in json.loads(subprocess.run(['cargo', 'metadata', '--format-version', '1', '--locked', '--filter-platform', 'x86_64-pc-windows-msvc'], cwd=src, capture_output=True, check=True).stdout)['packages'] if 'storytold/craft-libs' in (p['source'] or '')}
if nombres & usados: subprocess.run(['cargo', 'clean', '--release', '--target', 'x86_64-pc-windows-msvc', *(a for n in sorted(nombres & usados) for a in ('-p', n))], cwd=src, check=True)
