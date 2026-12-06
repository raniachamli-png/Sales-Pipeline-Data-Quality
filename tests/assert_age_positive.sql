-- Retourne les lignes dont l'âge est invalide (<= 0). 0 ligne = PASS.
select *
from {{ ref('stg_customers') }}
where age <= 0