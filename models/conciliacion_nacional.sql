select
    anio,
    fuente_a,
    fuente_b,
    sum(victimas_a)::integer as total_a,
    sum(victimas_b)::integer as total_b,
    sum(diferencia)::integer as diferencia,
    round(100.0 * sum(diferencia) / greatest(total_a, total_b), 1) as diferencia_pct,
    count(*) filter (estado = 'cuadra') as departamentos_que_cuadran,
    count(*) filter (estado like 'mas_en_%') as departamentos_que_no_cuadran
from {{ ref('conciliacion_departamento') }}
group by anio, fuente_a, fuente_b
order by anio, fuente_a, fuente_b
