# sales_pipeline : Data Preparation & dbt (partie de Rania)

Mini-projet universitaire : *Mise en place d'un Pipeline CI/CD et Data Testing automatisé avec dbt et GitHub Actions*.
Cette partie couvre : dataset CSV → DuckDB → dbt (seed + modèles SQL).
Dataset **de démonstration** (données fictives).

## Démarrage rapide

```bash
cd sales_pipeline
python3 -m venv .venv
source .venv/bin/activate            # Windows (PowerShell) : .venv\Scripts\Activate.ps1
pip install -r requirements.txt

dbt debug      # vérifie la connexion à DuckDB
dbt build      # charge le CSV (seed) + crée les modèles
python scripts/inspect_db.py   # affiche le contenu de la base
```

## Où lire quoi

| Fichier | Pour qui | Contenu |
|---|---|---|
| `HANDOFF_RANIA_TO_SALSABIL.md` | Salsabil | Tout pour reprendre le projet et ajouter les tests |
| `RANIA_DOCUMENTATION.md` | Rania | Explications simples + commandes de démonstration |
| `SCRIPT_ORAL_RANIA.md` | Rania | Discours oral slides 1 à 5 (6 min 30) |
| `QUESTIONS_RANIA.md` | Rania | Questions possibles du professeur + réponses |
| `docs/DATASET.md` | Toutes | Dictionnaire des données et règles de qualité |
| `RAPPORT_VERIFICATION.md` | Toutes | Ce qui a réellement été exécuté et vérifié |
| `presentation/Rania_Presentation.pptx` | Rania | Diapositives 1 à 5 |
