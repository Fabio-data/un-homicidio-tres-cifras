with limpio as (
    select fuente, anio, sum(victimas) as victimas
    from {{ ref('stg_homicidios') }}
    group by all
)

select n.anio, n.fuente_a, n.fuente_b
from {{ ref('conciliacion_nacional') }} as n
left join limpio as a on a.fuente = n.fuente_a and a.anio = n.anio
left join limpio as b on b.fuente = n.fuente_b and b.anio = n.anio
where n.total_a is distinct from a.victimas or n.total_b is distinct from b.victimas
