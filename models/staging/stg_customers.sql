-- ---------------------------------------------------------------
-- stg_customers : couche STAGING
-- Rôle : lire le seed brut, nommer/typer les colonnes proprement.
-- ATTENTION : aucune ligne n'est supprimée ici (pas de WHERE).
-- Les tests (not_null, age > 0, ...) doivent pouvoir voir les erreurs.
-- ---------------------------------------------------------------
select
    trim(customer_id)                       as customer_id,
    trim(customer_name)                     as customer_name,
    try_cast(age as integer)                as age,
    trim(city)                              as city,
    trim(order_id)                          as order_id,
    try_cast(order_date as date)            as order_date,
    try_cast(amount as decimal(10, 2))      as amount
from {{ ref('customers') }}
