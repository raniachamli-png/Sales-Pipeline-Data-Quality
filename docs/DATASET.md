# Dataset `customers.csv` : dictionnaire des données

> ⚠️ **Dataset de démonstration.** Les noms, âges, villes et montants ont été **générés artificiellement**
> pour ce projet universitaire. Ce ne sont **pas** de vraies données de clients ni de vraies ventes.
> Les montants sont exprimés en dirhams marocains (MAD), à titre d'exemple.

- Fichier : `seeds/customers.csv` (encodage UTF-8, séparateur virgule, fins de ligne LF)
- Contenu : **59 lignes** (1 ligne = 1 commande), **20 clients** (C001 à C020), commandes **O1001 à O1059**
- Période des commandes : du 2025-01-20 au 2026-11-14
- Version initiale **sans aucune erreur volontaire** : pas de valeur vide, pas de doublon, âges et montants positifs.

## Colonnes

| Colonne | Signification | Type brut dans le seed | Type après `stg_customers` | Exemple |
|---|---|---|---|---|
| `customer_id` | Identifiant du client. Un client peut avoir plusieurs commandes, donc plusieurs lignes. | texte (`varchar`) | `VARCHAR` | `C012` |
| `customer_name` | Nom complet du client (fictif). | texte | `VARCHAR` | `Karim Skalli` |
| `age` | Âge du client en années. | texte | `INTEGER` | `58` |
| `city` | Ville du client. 7 valeurs dans la version initiale. | texte | `VARCHAR` | `Tétouan` |
| `order_id` | Identifiant de la commande. **Unique** pour chaque ligne. | texte | `VARCHAR` | `O1002` |
| `order_date` | Date de la commande au format `AAAA-MM-JJ`. | texte | `DATE` | `2025-02-21` |
| `amount` | Montant de la commande en MAD, 2 décimales. | texte | `DECIMAL(10,2)` | `496.37` |

Valeurs de `city` dans la version initiale : Agadir, Casablanca, Fès, Marrakech, Rabat, Tanger, Tétouan.

## Règles de qualité attendues (à tester par Salsabil)

| # | Règle | Colonne(s) | Type de test suggéré |
|---|---|---|---|
| 1 | `order_id` ne contient pas de doublon | `order_id` | `unique` |
| 2 | `order_id` est toujours renseigné | `order_id` | `not_null` |
| 3 | `customer_id` est toujours renseigné | `customer_id` | `not_null` |
| 4 | `customer_name`, `city`, `order_date`, `amount` sont toujours renseignés | plusieurs | `not_null` |
| 5 | `city` fait partie de la liste des villes autorisées | `city` | `accepted_values` |
| 6 | Chaque `customer_id` d'une commande existe dans la table des clients | `fct_orders.customer_id` → `dim_customers.customer_id` | `relationships` |
| 7 | L'âge est strictement positif (`age > 0`) | `age` | test SQL personnalisé |
| 8 | Le montant est strictement positif (`amount > 0`) | `amount` | test SQL personnalisé |
| 9 | (optionnel) l'âge reste réaliste, par ex. entre 18 et 100 ; la date n'est pas dans le futur | `age`, `order_date` | test SQL personnalisé |

Remarque : un même client apparaît sur plusieurs lignes, donc `customer_id` **n'est pas** unique dans `stg_customers`
(il l'est dans `dim_customers`). Ne pas mettre `unique` sur `customer_id` dans le staging.
