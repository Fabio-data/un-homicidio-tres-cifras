# Un homicidio, tres cifras

¿Cuántos homicidios hubo en Colombia en 2024? MinDefensa dice 13.497, Medicina Legal 14.021 y la Fiscalía 13.296. Este proyecto descarga las tres fuentes, las lleva a los mismos códigos y muestra en qué años y departamentos no cuadran.

Lo hice pensando en periodistas de datos, investigadores y cualquiera que tenga que citar una de estas cifras y necesite saber cuánto cambia según la fuente.

**[Ver la página](https://fabio-data.github.io/un-homicidio-tres-cifras/)** · [Descargar la conciliación (CSV)](https://fabio-data.github.io/un-homicidio-tres-cifras/conciliacion.csv)

![mensual](https://github.com/Fabio-data/un-homicidio-tres-cifras/actions/workflows/mensual.yml/badge.svg)
![pruebas](https://github.com/Fabio-data/un-homicidio-tres-cifras/actions/workflows/pruebas.yml/badge.svg)

![La portada de la página: el título y las cifras de 2024 de MinDefensa, Medicina Legal y la Fiscalía.](estaticos/og.png)

## Lo que encontré

Cifras de las publicaciones disponibles en diciembre de 2026.

- **En 2022 Medicina Legal pasó de contar menos a contar más.** Hasta 2021 su cifra era la más baja; desde 2022 es la más alta. MinDefensa y la Fiscalía siguieron casi juntas hasta 2024, así que el cambio está en Medicina Legal. No encontré un documento público que lo explique.
- **Un total parecido puede esconder diferencias grandes.** En 2022, MinDefensa y Medicina Legal se separaban 2,9 % en el país, pero 16 de los 33 departamentos (contando a Bogotá) no cuadraban.
- **En 2025 MinDefensa tiene 917 víctimas más que la Fiscalía.** Es el año cerrado más reciente y la cifra todavía puede corregirse.

Que no cuadren no significa que alguna mienta: cada entidad registra un momento distinto. Tampoco son del todo independientes, porque la Policía y la Fiscalía intercambian registros. Y nada de esto sirve para ordenar departamentos por violencia, porque no tiene en cuenta su población.

## Cómo funciona

![Tres fuentes de datos.gov.co, MinDefensa, Medicina Legal y la Fiscalía, pasan por ingesta.py y quedan como fotos en Parquet; dbt y DuckDB las llevan a los mismos departamentos y dicen dónde cuadran, y pagina.py publica el resultado en GitHub Pages.](docs/arquitectura.svg)

| Fuente en datos.gov.co | Qué cuento | Años |
|---|---|---|
| [MinDefensa](https://www.datos.gov.co/d/m8fd-ahd9) | víctimas de homicidio intencional | desde 2015 |
| [Medicina Legal](https://www.datos.gov.co/d/vtub-3de2) | presuntos homicidios, cifras definitivas | 2015 a 2024 |
| [Fiscalía](https://www.datos.gov.co/d/hr73-zqjf) | víctimas mortales de homicidio intencional o feminicidio, sin repetir las de procesos conexos | desde 2018 |

| Modelo | Una fila por |
|---|---|
| `stg_homicidios` | fuente, mes y municipio, en la publicación más reciente |
| `conciliacion_departamento` | año, departamento y par de fuentes, con la diferencia y si cuadra |
| `conciliacion_nacional` | año y par de fuentes |

Dos cifras cuadran si difieren en 10 víctimas o menos, o en 5 % o menos. Si esa tolerancia no te convence, se cambia en [`dbt_project.yml`](dbt_project.yml).

## Cómo corre

GitHub Actions lo programa para el 20 de cada mes, aunque puede retrasarlo varias horas. El [DAG de Airflow](dags/homicidios.py) hace la misma ingesta y la misma conciliación con los mismos comandos, y se levanta en local con Docker.

![Una corrida completa en Airflow con sus cuatro tareas en verde: las tres descargas y la conciliación.](docs/airflow.png)

Las dos corridas en rojo de la captura son el incidente que cuento en [Lo que se ha roto](#lo-que-se-ha-roto).

- Cada foto lleva la fecha de publicación de la fuente. Si no hay una publicación nueva, la ingesta no hace nada: repetirla no duplica datos.
- Si la suma de lo descargado no coincide con el total que reporta el portal, la corrida falla en vez de guardar una foto a medias.
- Las descargas se reintentan 3 veces en Airflow. Las pruebas de datos no, porque repetirlas no arregla un dato malo.
- Las fotos se suben al repositorio antes de correr dbt. Si una prueba falla, no se pierden.

## Pruebas

Corren en cada push:

- Pruebas unitarias de dbt sobre la tolerancia y la limpieza de códigos y meses.
- Pruebas de que ninguna víctima se pierde entre modelos y de que cada departamento aparece una vez por año y par de fuentes.
- Pruebas de que el DAG carga en Airflow y de que concilia solo después de las tres descargas.
- Pruebas de que las cifras de la página son las de la base.

Si una publicación nueva contradice el texto sobre 2022, la página no se genera.

## Decisiones

- **Airflow en local y la corrida mensual en Actions.** Un Airflow administrado cuesta cientos de dólares al mes, y esto corre una vez al mes.
- **La Fiscalía como tercera fuente, no la Policía.** En 2024 el total de la Policía y el de MinDefensa difieren en un solo caso: compararlas no diría nada nuevo.
- **Guardar conteos, no víctimas.** Las fotos tienen totales por mes y municipio, sin datos de personas.

## Lo que se ha roto

- **26 de diciembre de 2026.** La primera corrida en Airflow falló con `KeyError: 'dbt_duckdb://macros/catalog.sql'`: dbt reutilizó en Linux una caché creada en Windows. El contenedor ahora usa su propia carpeta. No se perdieron datos.

## Costo: US$0

GitHub Actions y GitHub Pages son gratis en repositorios públicos.

## Correrlo en tu computador

```sh
uv sync
uv run python ingesta.py
uv run dbt build
uv run python pagina.py
```

Con Airflow, en http://localhost:8080 (usuario y clave `airflow`):

```sh
docker compose up --build -d
```

Usa Python 3.12, Airflow 3.4, dbt Core 1.12 con dbt-duckdb, DuckDB 2.0, GitHub Actions y GitHub Pages. Lo hizo [Fabio Marulanda](https://fabio-marulanda.netlify.app), que también mide [si los datos abiertos se actualizan](https://github.com/Fabio-data/observatorio-datos-abiertos).

## Licencia

El código está bajo licencia [MIT](LICENSE). Los datos son de MinDefensa, Medicina Legal y la Fiscalía en datos.gov.co, y la conciliación se comparte con licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es).
