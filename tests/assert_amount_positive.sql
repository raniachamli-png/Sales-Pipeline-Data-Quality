-- Retourne les lignes dont le montant est invalide (<= 0). 0 ligne = PASS.
select *
from {{ ref('stg_customers') }}
where amount <= 0