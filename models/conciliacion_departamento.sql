with por_fuente as (
    select fuente, anio, cod_depto, sum(victimas)::integer as victimas
    from {{ ref('stg_homicidios') }}
    where anio < year(publicada_el)
    group by all
),

anios as (
    select distinct fuente, anio from por_fuente
),

cifras as (
    select
        a.anio,
        d.cod_depto,
        d.departamento,
        a.fuente as fuente_a,
        b.fuente as fuente_b,
        coalesce(va.victimas, 0) as victimas_a,
        coalesce(vb.victimas, 0) as victimas_b,
        victimas_a - victimas_b as diferencia,
        round(100.0 * diferencia / greatest(victimas_a, victimas_b), 1) as diferencia_pct
    from anios as a
    join anios as b on a.anio = b.anio and a.fuente > b.fuente
    cross join {{ ref('departamentos') }} as d
    left join por_fuente as va on va.fuente = a.fuente and va.anio = a.anio and va.cod_depto = d.cod_depto
    left join por_fuente as vb on vb.fuente = b.fuente and vb.anio = b.anio and vb.cod_depto = d.cod_depto
    where va.victimas is not null or vb.victimas is not null
)

select
    *,
    case
        when cod_depto = 'sin_dato' then 'sin_departamento'
        when abs(diferencia) <= {{ var('tolerancia_casos') }}
            or abs(diferencia_pct) <= {{ var('tolerancia_pct') }} then 'cuadra'
        when diferencia > 0 then 'mas_en_' || fuente_a
        else 'mas_en_' || fuente_b
    end as estado
from cifras
