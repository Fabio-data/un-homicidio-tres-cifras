with limpio as (
    select
        fuente,
        publicada_el,
        anio::integer as anio,
        coalesce(
            try_cast(mes as integer),
            list_position(
                ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
                 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
                lower(trim(mes))
            )
        ) as mes,
        case
            when cod_depto is null or length(cod_depto) > 2 then 'sin_dato'
            else lpad(cod_depto, 2, '0')
        end as cod_depto,
        case
            when cod_depto is null or length(cod_depto) > 2 or cod_muni is null then 'sin_dato'
            else lpad(cod_muni, 5, '0')
        end as cod_muni,
        sum(victimas)::integer as victimas
    from (
        select * replace (coalesce(cod_depto, left(lpad(cod_muni, 5, '0'), 2)) as cod_depto)
        from {{ source('datos_gov_co', 'fotos') }}
        qualify publicada_el = max(publicada_el) over (partition by fuente)
    )
    group by all
)

select
    *,
    anio < year(publicada_el)
        and coalesce(bool_or(mes = 12) over (partition by fuente, anio), false) as anio_cerrado
from limpio
