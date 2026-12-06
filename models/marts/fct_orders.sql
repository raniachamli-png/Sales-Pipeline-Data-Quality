-- ---------------------------------------------------------------
-- fct_orders : DONNÉES NETTOYÉES (1 ligne = 1 commande)
-- Ne garde que les commandes valides (montant positif, date lisible).
-- ---------------------------------------------------------------
select
    order_id,
    customer_id,
    order_date,
    amount
from {{ ref('stg_customers') }}
where order_id is not null
  and customer_id is not null
  and order_date is not null
  and amount > 0
