# Molecular Food Pairing — front-end Streamlit

Interface de l'API [mfp-api](https://github.com/Maneixx/mfp-api) : choisir un ingrédient, voir ses partenaires (proches chimiquement ou exotiques), le score de compatibilité chimique, le style de l'accord et les radars de molécules et de notes aromatiques communes.

## Lancer en local

1. Créer `.streamlit/secrets.toml` (non versionné) avec l'adresse de l'API :
   ```toml
   API_URL = "https://<votre-api>.run.app"
   ```
   Pour une API lancée en local : `API_URL = "http://localhost:8000"`.
2. Installer et lancer :
   ```bash
   uv sync
   uv run streamlit run app.py
   ```

## Endpoints de l'API utilisés

| Endpoint | Usage dans l'app |
|---|---|
| `/categories`, `/pick_category` | listes déroulantes catégorie et ingrédient |
| `/top_pairing` | partenaires « Proches » : le plus de molécules communes |
| `/exotic_pairings` | partenaires « Exotiques » : compatibles mais rarement cuisinés ensemble |
| `/chem_compatibility_score` | jauge de compatibilité chimique et « pont moléculaire » |
| `/exotic` | style de l'accord (classique, exotique, non testé…) et score exotique |
| `/radars` | radars des molécules et des notes aromatiques communes |
