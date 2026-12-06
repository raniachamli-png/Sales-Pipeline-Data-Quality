-- ---------------------------------------------------------------
-- dim_customers : DONNÉES NETTOYÉES (1 ligne = 1 client)
-- Le nettoyage se fait ICI (après le staging), pas dans le staging.
-- ---------------------------------------------------------------
select distinct
    customer_id,
    customer_name,
    age,
    city
from {{ ref('stg_customers') }}
where customer_id is not null
  and age > 0
