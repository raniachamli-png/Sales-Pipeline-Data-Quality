# Transfert Rania → Salsabil : partie « Data Preparation & dbt »

Salut Salsabil 👋
Ce document te permet de reprendre le projet **sans rien reconstruire**. Tout ce qui est décrit ici a été
réellement exécuté (voir `RAPPORT_VERIFICATION.md`). Ta partie : **Data Testing & Data Quality**.

> ⚠️ Le dataset est un **dataset de démonstration** (données fictives générées pour le projet).

---

## 1. Ce que Rania a réalisé

1. Création du dataset `seeds/customers.csv` (59 lignes, 20 clients, **version initiale sans erreur**).
2. Création du projet dbt `sales_pipeline` configuré pour **DuckDB** (`dbt-core 1.11.17` + `dbt-duckdb 1.11.1`).
3. Import du CSV dans DuckDB avec `dbt seed` (toutes les colonnes en texte = données brutes).
4. Modèle de **staging** `stg_customers` : renomme/nettoie les espaces/convertit les types, **sans supprimer aucune ligne**.
5. Deux modèles de **données nettoyées** : `dim_customers` (1 ligne par client) et `fct_orders` (1 ligne par commande).
6. Vérification : `dbt debug`, `dbt seed`, `dbt run`, `dbt build` → tout est vert (4/4).
7. Test sur un clone propre (nouveau venv depuis `requirements.txt`) → `dbt build` OK.
8. Documentation du projet (ce fichier, `docs/DATASET.md`, `README.md`).

**Ce qui n'est PAS fait (c'est ta partie)** : aucun test de qualité n'a été écrit, aucun scénario PASS/FAIL n'a
été démontré. Le dossier `tests/` est vide et les fichiers `.yml` ne contiennent que des descriptions.

---

## 2. Structure du projet

```
sales_pipeline/
├── seeds/
│   └── customers.csv              ← dataset CSV (données brutes)
├── models/
│   ├── staging/
│   │   ├── stg_customers.sql      ← staging : types + noms, AUCUNE ligne supprimée
│   │   └── _staging.yml           ← descriptions des colonnes  ← TES TESTS ICI
│   └── marts/
│       ├── dim_customers.sql      ← clients nettoyés (1 ligne / client)
│       ├── fct_orders.sql         ← commandes nettoyées (1 ligne / commande)
│       └── _marts.yml             ← descriptions des colonnes  ← TES TESTS ICI
├── tests/                         ← TES tests SQL personnalisés (vide pour l'instant)
├── scripts/inspect_db.py          ← affiche le contenu de la base (outil de démo)
├── docs/DATASET.md                ← dictionnaire des données + règles de qualité
├── presentation/Rania_Presentation.pptx
├── dbt_project.yml                ← configuration du projet dbt
├── profiles.yml                   ← connexion DuckDB
├── requirements.txt               ← dépendances (versions figées)
├── .gitignore
└── (fichiers .md de documentation)
```

Flux des données :

```
seeds/customers.csv ──dbt seed──► main.customers (brut, tout en texte)
                                      │
                                      ▼  ref('customers')
                               stg_customers  (VUE : types corrects, 59 lignes, rien supprimé)
                                   │        │
                    ┌──────────────┘        └──────────────┐
                    ▼                                      ▼
            dim_customers (TABLE)                   fct_orders (TABLE)
          clients valides, 20 lignes             commandes valides, 59 lignes
```

---

## 3. Rôle de chaque fichier

| Fichier | Rôle | À toucher ? |
|---|---|---|
| `dbt_project.yml` | Nom du projet (`sales_pipeline`), dossiers, matérialisation (staging = vue, marts = tables), types du seed (tout en `varchar`). | Rarement |
| `profiles.yml` | Connexion DuckDB : `type: duckdb`, `path: sales_pipeline.duckdb`, `threads: 1`. Le nom du profil (`sales_pipeline`) **doit rester identique** à celui de `dbt_project.yml`. | Non |
| `requirements.txt` | `dbt-core==1.11.17`, `dbt-duckdb==1.11.1`, `duckdb==2.0.1`. | Non (sauf mise à jour concertée) |
| `seeds/customers.csv` | Données brutes. | Seulement pour les scénarios FAIL (voir §8) |
| `models/staging/stg_customers.sql` | Convertit : `age`→entier, `order_date`→date, `amount`→décimal(10,2), supprime les espaces. | **Ne pas ajouter de `WHERE`** |
| `models/marts/dim_customers.sql` | Garde les clients avec `customer_id` non nul et `age > 0`. | Non |
| `models/marts/fct_orders.sql` | Garde les commandes avec identifiants/date non nuls et `amount > 0`. | Non |
| `models/staging/_staging.yml`, `models/marts/_marts.yml` | Descriptions des colonnes. **C'est ici que tu ajoutes `data_tests:`.** | **Oui** |
| `tests/` | Dossier des tests SQL personnalisés (« singular tests »). | **Oui** |
| `.gitignore` | Ignore `.venv/`, `target/`, `logs/`, `*.duckdb`. | Non |

---

## 4. Commandes à exécuter

```bash
cd sales_pipeline
python3 -m venv .venv
source .venv/bin/activate              # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements.txt

dbt debug                              # connexion OK ? → "All checks passed!"
dbt seed                               # charge customers.csv → 59 lignes
dbt run                                # crée stg_customers, dim_customers, fct_orders
dbt build                              # seed + run (+ tes tests quand ils existeront) : PASS=4 actuellement
dbt test                               # lance uniquement les tests (à utiliser une fois tes tests écrits)
dbt build --select stg_customers       # un seul modèle (et ses tests)
python scripts/inspect_db.py           # voir le contenu de la base
```

Résultat actuel de `dbt build` : `PASS=4 WARN=0 ERROR=0 SKIP=0 TOTAL=4` (1 seed + 1 vue + 2 tables).
La base `sales_pipeline.duckdb` est **créée automatiquement** (elle n'est pas dans Git : normal).

---

## 5. Structure des données

Voir le détail dans **`docs/DATASET.md`**. En résumé : 7 colonnes
`customer_id, customer_name, age, city, order_id, order_date, amount` ; 1 ligne = 1 commande ;
un client peut avoir plusieurs commandes (donc `customer_id` **n'est pas unique** dans le staging).

## 6. Règles de qualité attendues

| Règle | Colonne(s) | Test dbt |
|---|---|---|
| Pas de doublon d'identifiant de commande | `order_id` | `unique` |
| Pas de valeur manquante | `order_id`, `customer_id`, `customer_name`, `city`, `order_date`, `amount`, `age` | `not_null` |
| Ville dans la liste autorisée (Agadir, Casablanca, Fès, Marrakech, Rabat, Tanger, Tétouan) | `city` | `accepted_values` |
| Chaque commande a un client existant | `fct_orders.customer_id` → `dim_customers.customer_id` | `relationships` |
| Âge strictement positif | `age` | test SQL personnalisé |
| Montant strictement positif | `amount` | test SQL personnalisé |
| Scénarios **PASS** (données propres) et **FAIL** (données volontairement corrompues) | — | à démontrer |

## 7. Où ajouter tes tests

| Type de test | Où | Cible conseillée |
|---|---|---|
| `unique`, `not_null`, `accepted_values` | `models/staging/_staging.yml` (sous `columns:` → `data_tests:`) | `stg_customers` : c'est la couche qui contient **toutes** les lignes, donc elle peut révéler les erreurs |
| `relationships` | `models/marts/_marts.yml` | `fct_orders.customer_id` → `dim_customers` |
| Tests SQL personnalisés (âge, montant) | fichiers `.sql` dans `tests/` | requête sur `{{ ref('stg_customers') }}` qui **retourne les lignes fautives** |

Exemple de syntaxe (**vérifiée avec cette version de dbt**, à adapter et compléter par toi) :

```yaml
# models/staging/_staging.yml (extrait)
      - name: order_id
        data_tests: [unique, not_null]
      - name: city
        data_tests:
          - accepted_values:
              arguments:
                values: ['Tétouan', 'Tanger']   # ← à compléter avec la liste complète
```

```sql
-- tests/assert_age_positive.sql : un test SQL réussit s'il retourne 0 ligne
select * from {{ ref('stg_customers') }} where age <= 0
```

---

## 8. Précautions techniques (importantes)

1. **Le staging ne filtre rien, volontairement.** Si tu ajoutes un `WHERE age > 0` dans `stg_customers`, tes tests ne verront plus les erreurs. Le nettoyage est fait **après**, dans `dim_customers` et `fct_orders`.
2. **Le seed est 100 % texte.** Un âge comme `abc` ne bloque donc pas `dbt seed`. Dans le staging, la conversion utilise `try_cast` : une valeur impossible à convertir devient `NULL` et sera attrapée par `not_null`. Un âge négatif (`-5`) reste `-5` et sera attrapé par ton test d'âge positif.
3. **Une cellule vide dans le CSV devient `NULL`** (observé lors de nos essais), donc `not_null` la détecte.
4. **Après toute modification du CSV, relance `dbt seed` ET `dbt run` (ou simplement `dbt build`).** Les tables `dim_customers` et `fct_orders` ne sont pas mises à jour par `dbt seed` seul ; `dbt test` lirait alors d'anciennes données. (`stg_customers` est une vue : elle suit toujours le seed.)
5. **Piège du `relationships` :** si tu crées un client avec un âge invalide, il disparaît de `dim_customers` alors que ses commandes restent dans `fct_orders` → le test `relationships` peut échouer. C'est un comportement normal à bien comprendre avant ta démo.
6. **Scénarios FAIL : ne jamais commiter un CSV corrompu sur la branche principale.** Travaille sur une copie ou une branche (`git switch -c scenario-fail`), ou garde `customers.csv` d'origine de côté, puis restaure-le. Si tu veux, garde ta version « FAIL » dans un fichier séparé.
7. **DuckDB n'accepte qu'un seul processus en écriture.** Ferme les autres outils connectés à `sales_pipeline.duckdb` avant de lancer dbt. Le `threads: 1` du profil est voulu.
8. **Lance toujours dbt depuis le dossier `sales_pipeline/`** : le chemin de la base (`sales_pipeline.duckdb`) et `profiles.yml` sont relatifs à ce dossier.
9. **Versions figées :** ne change pas les versions de `requirements.txt` sans prévenir (testé avec Python 3.12.3).
10. **Pour GitHub Actions (partie suivante du projet) :** la base n'est pas dans Git, il faut donc que le workflow lance bien `dbt build` (qui fait `seed` puis `run` puis les tests) depuis le dossier du projet, après `pip install -r requirements.txt`. `profiles.yml` est dans le dépôt, donc pas besoin de `--profiles-dir`.

---

## 9. Prochaines étapes pour continuer

1. Récupérer le projet, créer le venv, lancer `dbt build` → vérifier `PASS=4`.
2. Lire `docs/DATASET.md` (règles de qualité).
3. Écrire les tests génériques (`unique`, `not_null`, `accepted_values`, `relationships`).
4. Écrire les 2 tests SQL personnalisés (âge positif, montant positif) dans `tests/`.
5. Lancer `dbt test` sur les données propres → scénario **PASS**.
6. Corrompre volontairement une copie des données (voir précaution n°6), relancer `dbt seed`, `dbt run`, `dbt test` → scénario **FAIL**, noter quels tests échouent.
7. Restaurer le CSV d'origine, vérifier que tout repasse au vert.
8. Transmettre à la personne qui configure GitHub Actions (voir précaution n°10).

## 10. Première mise en ligne sur GitHub (si le dépôt n'existe pas encore)

```bash
cd sales_pipeline
git init
git add .
git status        # vérifie que .venv/, target/ et *.duckdb ne sont PAS listés
git commit -m "Ajout du projet dbt sales_pipeline (partie Data Preparation)"
git branch -M main
git remote add origin <URL_DU_DEPOT>
git push -u origin main
```
(`<URL_DU_DEPOT>` = adresse du dépôt GitHub de l'équipe. Je n'ai pas poussé de code : aucun dépôt n'a été fourni.)

Bon courage ! — Rania
