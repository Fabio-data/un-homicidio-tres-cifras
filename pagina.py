import shutil
from html import escape
from pathlib import Path

import duckdb
import yaml

from ingesta import FUENTES as INGESTA

SALIDA = Path("sitio")
ESTATICOS = Path("estaticos")
REPO = "https://github.com/Fabio-data/un-homicidio-tres-cifras"
SITIO = "https://fabio-data.github.io/un-homicidio-tres-cifras/"
OBSERVATORIO = "https://fabio-data.github.io/observatorio-datos-abiertos/"
PORTAFOLIO = "https://fabio-marulanda.netlify.app"
MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]
FUENTES = {
    "mindefensa": {
        "nombre": "MinDefensa",
        "cuenta": "Víctimas de homicidio intencional. En 2024 su total y el de la Policía difieren en un solo caso.",
    },
    "medicina_legal": {
        "nombre": "Medicina Legal",
        "cuenta": "Presuntos homicidios, clasificados en la necropsia. No define si hubo delito.",
    },
    "fiscalia": {
        "nombre": "Fiscalía",
        "cuenta": "Víctimas mortales en procesos penales por homicidio intencional o feminicidio.",
    },
}
PARES = [
    ("mindefensa", "medicina_legal"),
    ("mindefensa", "fiscalia"),
    ("medicina_legal", "fiscalia"),
]
GIRO = 2022
FAVICON = (
    "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' fill='%2310110f'/>"
    "<path fill='%23a7adaa' d='M5 21h6v6H5zM13 21h6v6h-6zM21 21h6v6h-6zM5 13h6v6H5zM13 13h6v6h-6z'/>"
    "<path fill='%23f7a51c' d='M20.6 6.2l5.8-1.6 1.6 5.8-5.8 1.6z'/></svg>"
)

con = duckdb.connect("homicidios.duckdb", read_only=True)


def num(n):
    return f"{n:,}".replace(",", ".")


def signo(n):
    return f"{'+' if n > 0 else '−' if n < 0 else ''}{num(abs(n))}"


def fecha(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def marca(fuente):
    return f'<i class="m {fuente}"></i>'


totales = {f: {} for f in FUENTES}
for fuente, anio, victimas in con.sql("""
    select fuente, anio, sum(victimas)::integer from stg_homicidios
    where anio_cerrado and anio >= (select min(anio) from conciliacion_nacional)
    group by all order by all
""").fetchall():
    totales[fuente][anio] = victimas
publicada = dict(
    con.sql("select distinct fuente, publicada_el from stg_homicidios").fetchall()
)
tolerancia = yaml.safe_load(Path("dbt_project.yml").read_text(encoding="utf-8"))["vars"]
anios = sorted({a for t in totales.values() for a in t})
comunes = [a for a in anios if all(a in t for t in totales.values())]
ultimo = comunes[-1]
cifras = {f: totales[f][ultimo] for f in FUENTES}
distancia = max(cifras.values()) - min(cifras.values())

for a in anios:
    ml = totales["medicina_legal"].get(a)
    otras = [t[a] for f, t in totales.items() if f != "medicina_legal" and a in t]
    if ml and not (ml < min(otras) if a < GIRO else ml > max(otras)):
        raise SystemExit(f"{a} contradice el texto sobre el giro de {GIRO}: revísalo")

valores = [v for t in totales.values() for v in t.values()]
piso = min(valores) // 1000 * 1000
techo = -(-max(valores) // 500) * 500


def px(anio):
    return round(100 * (anio - anios[0]) / (anios[-1] - anios[0]), 3)


def py(victimas):
    return round(100 * (techo - victimas) / (techo - piso), 3)


rejilla = "".join(
    f'<span class="g-y" style="top:{py(v)}%"><b>{num(v)}</b></span>'
    for v in range(piso, techo + 1, 1000)
)
eje = "".join(
    f'<span class="g-x{" par" if i % 2 else ""}" style="left:{px(a)}%">{a}</span>'
    for i, a in enumerate(anios)
)
lineas = "".join(
    f'<polyline class="{f}" points="{" ".join(f"{px(a)},{py(v)}" for a, v in t.items())}"/>'
    for f, t in totales.items()
)
puntos = "".join(
    f'<i class="g-p {f}" style="left:{px(a)}%;top:{py(v)}%"></i>'
    for f, t in totales.items()
    for a, v in t.items()
)
nombres = "".join(
    f'<span class="g-n{" adentro" if max(t) < anios[-1] else ""}" style="left:{px(max(t))}%;top:{py(t[max(t)])}%">'
    f"{FUENTES[f]['nombre']}</span>"
    for f, t in totales.items()
)
ancho = 100 / (len(anios) - 1)
zonas = "".join(
    f'<div class="g-z" tabindex="0" role="img" style="left:{px(a) - ancho / 2:.3f}%;width:{ancho:.3f}%" data-t="{a}" data-f="'
    + "|".join(f"{f}:{num(t[a])}" for f, t in totales.items() if a in t)
    + f'" aria-label="{a}: '
    + ", ".join(
        f"{FUENTES[f]['nombre']} {num(t[a])}" for f, t in totales.items() if a in t
    )
    + '"></div>'
    for a in anios
)
filas_totales = "".join(
    f'<tr><th scope="row">{a}</th>'
    + "".join(f"<td>{num(t[a]) if a in t else '—'}</td>" for t in totales.values())
    + "</tr>"
    for a in reversed(anios)
)


def matriz(a, b):
    na, nb = FUENTES[a]["nombre"], FUENTES[b]["nombre"]
    celdas = {}
    for depto, anio, va, vb, dif, estado in con.execute(
        """
        select departamento, anio, victimas_a, victimas_b, diferencia, estado
        from conciliacion_departamento where fuente_a = ? and fuente_b = ?
        """,
        [a, b],
    ).fetchall():
        celdas.setdefault(depto, {})[anio] = (va, vb, dif, estado)
    columnas = sorted({x for fila in celdas.values() for x in fila})
    orden = sorted(
        celdas,
        key=lambda d: (
            d == "Sin información",
            d.translate(str.maketrans("áéíóú", "aeiou")),
        ),
    )
    cuerpo = ""
    for d in orden:
        cuerpo += f'<tr><th scope="row">{escape(d)}</th>'
        for x in columnas:
            if x not in celdas[d]:
                cuerpo += '<td class="nada">·</td>'
                continue
            va, vb, dif, estado = celdas[d][x]
            clase = estado.removeprefix("mas_en_")
            cuerpo += (
                f'<td class="{clase}" data-v="{num(va)}|{num(vb)}">{signo(dif)}</td>'
            )
        cuerpo += "</tr>"
    resumen = dict(
        con.execute(
            "select anio, departamentos_que_no_cuadran from conciliacion_nacional where fuente_a = ? and fuente_b = ?",
            [a, b],
        ).fetchall()
    )
    pie = "".join(f"<td>{resumen[x]}</td>" for x in columnas)
    cabeza = "".join(f'<th scope="col">{x}</th>' for x in columnas)
    return (
        f'<div class="par-matriz" id="{a}-{b}" data-a="{a}" data-b="{b}">'
        f'<ul class="clave"><li>{marca(a)}{na} cuenta más (+)</li><li>{marca(b)}{nb} cuenta más (−)</li>'
        '<li><i class="m cuadra"></i>Cuadran</li></ul>'
        f'<div class="marco" tabindex="0" role="region" aria-label="{na} menos {nb}, por departamento y año">'
        f'<table class="matriz"><caption class="sr-only">Víctimas en {na} menos víctimas en {nb}</caption>'
        f'<thead><tr><th scope="col">Departamento</th>{cabeza}</tr></thead><tbody>{cuerpo}</tbody>'
        f'<tfoot><tr><th scope="row">No cuadran</th>{pie}</tr></tfoot></table></div></div>'
    )


COLUMNAS = 58
llenas, sobran = divmod(distancia, COLUMNAS)
campo = (
    f'<svg viewBox="0 0 {COLUMNAS * 10 - 2} {-(-distancia // COLUMNAS) * 10 - 2}" aria-hidden="true">'
    '<defs><pattern id="cuadro" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="8" height="8"/></pattern></defs>'
    f'<path fill="url(#cuadro)" d="M0 0h{COLUMNAS * 10}v{llenas * 10}H0zM0 {llenas * 10}h{sobran * 10}v10H0z"/></svg>'
)
botones = "".join(
    f'<button type="button" data-par="{a}-{b}" aria-pressed="{"true" if i == 0 else "false"}">'
    f"{FUENTES[a]['nombre']} y {FUENTES[b]['nombre']}</button>"
    for i, (a, b) in enumerate(PARES)
)
hero = "".join(
    f'<li class="{f}">{marca(f)}<span class="h-nombre">{d["nombre"]}</span><b>{num(cifras[f])}</b><p>{d["cuenta"]}</p></li>'
    for f, d in FUENTES.items()
)
fichas = "".join(
    f'<li>{marca(f)}<div><a href="https://www.datos.gov.co/d/{INGESTA[f]["id"]}">{d["nombre"]}</a>'
    f"<span>Publicación del {fecha(publicada[f])}. Uso los años {min(totales[f])} a {max(totales[f])}.</span></div></li>"
    for f, d in FUENTES.items()
)
descripcion = (
    f"En {ultimo}, Colombia tuvo {', '.join(num(v) for v in list(cifras.values())[:-1])} o {num(cifras['fiscalia'])} "
    "homicidios, según la entidad que los cuente. Comparo las tres fuentes por departamento y año."
)
css = (ESTATICOS / "estilo.css").read_text(encoding="utf-8")
js = (ESTATICOS / "app.js").read_text(encoding="utf-8")

SALIDA.mkdir(exist_ok=True)
shutil.copytree(ESTATICOS / "fuentes", SALIDA / "fuentes", dirs_exist_ok=True)
shutil.copy(ESTATICOS / "og.png", SALIDA)
con.sql(
    "copy (from conciliacion_departamento order by anio, cod_depto, fuente_a, fuente_b) "
    f"to '{(SALIDA / 'conciliacion.csv').as_posix()}'"
)
(SALIDA / "index.html").write_text(
    f"""<!DOCTYPE html>
<html lang="es-CO">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Un homicidio, tres cifras</title>
<meta name="description" content="{descripcion}">
<meta name="theme-color" content="#10110f">
<link rel="canonical" href="{SITIO}">
<link rel="icon" href="{FAVICON}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_CO">
<meta property="og:title" content="Un homicidio, tres cifras">
<meta property="og:description" content="{descripcion}">
<meta property="og:url" content="{SITIO}">
<meta property="og:image" content="{SITIO}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Un homicidio, tres cifras: los homicidios de 2024 según MinDefensa, Medicina Legal y la Fiscalía.">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fuentes/instrument-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fuentes/anybody.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>
<script>document.documentElement.classList.add("js")</script>
</head>
<body data-tono="tinta">
<a class="skip" href="#contenido">Saltar al informe</a>
<header class="wrap top">
<a class="brand" href="{PORTAFOLIO}">Fabio Marulanda</a>
<nav aria-label="Enlaces del informe">
<a href="#metodo">Método</a>
<a href="conciliacion.csv" download>CSV</a>
<a href="{REPO}">Código</a>
</nav>
</header>
<main id="contenido">
<section class="wrap hero" aria-labelledby="titulo">
<h1 id="titulo">Un homicidio, <span class="ancha">tres cifras</span></h1>
<div>
<p class="respuesta">¿Cuántos homicidios hubo en Colombia en {ultimo}? Depende de la entidad que los cuente. Entre la cifra más alta y la más baja hay <strong>{num(distancia)} víctimas</strong> de diferencia.</p>
</div>
<figure class="victimas">{campo}<figcaption>Cada cuadro es una de esas {num(distancia)} víctimas.</figcaption></figure>
<ol class="cifras" aria-label="Homicidios en {ultimo} según cada fuente">{hero}</ol>
</section>

<section class="wrap bloque" aria-labelledby="t-giro">
<div class="cabeza">
<h2 id="t-giro">En {GIRO}, Medicina Legal pasó de contar menos a contar más</h2>
<p>Hasta {GIRO - 1} su cifra era la más baja. Desde {GIRO} es la más alta, mientras MinDefensa y la Fiscalía siguieron casi juntas hasta 2024. No encontré un documento público que explique el cambio.</p>
</div>
<ul class="clave" aria-hidden="true">{"".join(f'<li><i class="l {f}"></i>{d["nombre"]}</li>' for f, d in FUENTES.items())}</ul>
<div class="grafica">
<div class="g-area">
{rejilla}{eje}
<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{lineas}</svg>
{puntos}{nombres}{zonas}
</div>
</div>
<p class="nota">Víctimas por año en todo el país. El eje empieza en {num(piso)}, no en cero, para que se vea la distancia entre las fuentes. La Fiscalía entra desde {min(totales["fiscalia"])} y las cifras definitivas de Medicina Legal llegan a {max(totales["medicina_legal"])}.</p>
<details>
<summary>Ver los totales de cada año</summary>
<div class="marco"><table class="tabla"><caption class="sr-only">Víctimas por año y fuente</caption><thead><tr><th scope="col">Año</th>{"".join(f'<th scope="col">{d["nombre"]}</th>' for d in FUENTES.values())}</tr></thead><tbody>{filas_totales}</tbody></table></div>
</details>
</section>

<section class="wrap bloque" aria-labelledby="t-deptos">
<div class="cabeza">
<h2 id="t-deptos">Dónde no cuadran</h2>
<p>Cada casilla resta las víctimas de una fuente a las de la otra. Si la diferencia pasa de la tolerancia, la casilla toma el color de la que cuenta más. Un total nacional parecido puede esconder departamentos muy distintos.</p>
</div>
<div class="pares" role="group" aria-label="Fuentes que se comparan">{botones}</div>
{"".join(matriz(a, b) for a, b in PARES)}
<p class="nota">Dos cifras cuadran si difieren en {tolerancia["tolerancia_casos"]} víctimas o menos, o en {tolerancia["tolerancia_pct"]} % o menos. «Sin información» reúne los casos sin departamento y no se evalúa. El punto (·) indica que ninguna de las dos reporta casos.</p>
</section>

<section class="wrap bloque" id="metodo" data-tono="palido" aria-labelledby="t-metodo">
<div class="cabeza"><h2 id="t-metodo">Cómo las comparo</h2></div>
<div class="metodo">
<div>
<p>Descargo las tres fuentes de datos.gov.co, las sumo por mes y municipio y guardo una copia de cada publicación. Después llevo todo a los mismos códigos de departamento y comparo las fuentes de dos en dos, solo en años cerrados.</p>
<p>Que no cuadren no significa que alguna mienta. Cada entidad registra un momento distinto: el registro policial, la necropsia o el proceso penal. Tampoco son del todo independientes, porque la Policía y la Fiscalía intercambian registros.</p>
<p>Las cifras se corrigen con el tiempo, sobre todo las del año más reciente. Esta página compara fuentes; no sirve para ordenar departamentos por violencia, porque no tiene en cuenta su población.</p>
</div>
<ul class="fichas">{fichas}</ul>
</div>
</section>
</main>
<footer class="wrap pie" data-tono="tinta">
<p>Datos de MinDefensa, Medicina Legal y la Fiscalía en datos.gov.co, agregados por mí. <a href="conciliacion.csv" download>La conciliación en CSV</a> se comparte con licencia <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es">CC BY-SA 4.0</a>.</p>
<p>Lo hizo <a href="{PORTAFOLIO}">Fabio Marulanda</a>, que también mide <a href="{OBSERVATORIO}">si los datos abiertos se actualizan</a>.</p>
</footer>
<div class="tt" id="tt" data-tono="palido" aria-hidden="true"><p></p><dl></dl></div>
<script>{js}</script>
</body>
</html>
""",
    encoding="utf-8",
)
print(
    f"{SALIDA / 'index.html'}: {ultimo}, {distancia} víctimas entre la cifra más alta y la más baja"
)
