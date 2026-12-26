select anio, cod_depto, fuente_a, fuente_b
from {{ ref('conciliacion_departamento') }}
group by all
having count(*) > 1
