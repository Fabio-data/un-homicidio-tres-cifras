import sys
from pathlib import Path
from urllib.parse import quote

import duckdb

PORTAL = "https://www.datos.gov.co"
CARPETA = Path("datos/fotos")

FUENTES = {
    "mindefensa": {
        "id": "m8fd-ahd9",
        "anio": "date_extract_y(fecha_hecho)",
        "mes": "date_extract_m(fecha_hecho)",
        "cod_depto": "cod_depto",
        "cod_muni": "cod_muni",
        "victimas": "sum(cantidad)",
    },
    "medicina_legal": {
        "id": "vtub-3de2",
        "anio": "a_o_del_hecho",
        "mes": "mes_del_hecho",
        "cod_depto": "codigo_dane_departamento",
        "cod_muni": "codigo_dane_municipio",
        "victimas": "count(*)",
    },
    "fiscalia": {
        "id": "hr73-zqjf",
        "anio": "a_o_hecho",
        "mes": "mes_hecho",
        "cod_muni": "cod_dane_hecho",
        "victimas": "count(*)",
        "donde": "occiso_homi_femi='Si' and vinculacion_interviniente='VINCULACION_ORIGEN'"
        " and caracterizacion_homicidio_femi in ('Homicidio Intencional O Con Dolo','Feminicidio')"
        " and a_o_hecho between '2018' and '2099'",
    },
}
LLAVES = ["anio", "mes", "cod_depto", "cod_muni"]


def consulta(fuente, **parametros):
    if "donde" in fuente:
        parametros["where"] = fuente["donde"]
    partes = "&".join(f"${k}={quote(v)}" for k, v in parametros.items())
    return f"{PORTAL}/resource/{fuente['id']}.json?{partes}"


def tomar_foto(con, nombre, fuente):
    [(publicada_el,)] = con.execute(
        """
        select (to_timestamp(rowsUpdatedAt) at time zone 'America/Bogota')::date
        from read_json(?, columns = {rowsUpdatedAt: 'BIGINT'}, maximum_object_size = 100000000)
        """,
        [f"{PORTAL}/api/views/{fuente['id']}.json"],
    ).fetchall()

    destino = CARPETA / nombre / f"{publicada_el}.parquet"
    if destino.exists():
        print(f"{nombre}: la publicación del {publicada_el} ya estaba guardada")
        return

    [(total,)] = con.execute(
        "select victimas from read_json(?, columns = {victimas: 'BIGINT'})",
        [consulta(fuente, select=f"{fuente['victimas']} as victimas")],
    ).fetchall()

    llaves = [c for c in LLAVES if c in fuente]
    campos = [f"{fuente[c]} as {c}" for c in [*llaves, "victimas"]]
    url = consulta(
        fuente, select=",".join(campos), group=",".join(llaves), limit="1000000"
    )
    con.execute(
        """
        create or replace table crudo as
        select * from read_json(?, columns = {
            anio: 'VARCHAR', mes: 'VARCHAR', cod_depto: 'VARCHAR', cod_muni: 'VARCHAR', victimas: 'BIGINT'
        })
        """,
        [url],
    ).fetchall()

    [(recibidas,)] = con.execute("select sum(victimas) from crudo").fetchall()
    if recibidas != total:
        raise SystemExit(
            f"{nombre}: llegaron {recibidas} de {total} víctimas. No guardo una foto incompleta."
        )

    destino.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        copy (
            select '{nombre}' as fuente, date '{publicada_el}' as publicada_el, *
            from crudo
            order by anio, mes, cod_depto, cod_muni
        ) to '{destino.as_posix()}' (compression zstd, compression_level 19)
    """).fetchall()
    print(f"{nombre}: {total} víctimas en la publicación del {publicada_el}")


if __name__ == "__main__":
    con = duckdb.connect()
    con.execute("set http_timeout = 120").fetchall()
    for nombre in sys.argv[1:] or FUENTES:
        tomar_foto(con, nombre, FUENTES[nombre])
