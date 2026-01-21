# 🧩 Streamlit AWS Manager

Une application Streamlit moderne pour uploader des fichiers vers S3 et exporter des données depuis DynamoDB vers CSV (compatible Excel).

## 🚀 Fonctionnalités

- **Look & Feel Premium** : Thème **Pastel** (Bleu & Corail) avec support complet des modes **Clair** et **Foncé**.
- **Upload S3** : Interface intuitive avec suivi du statut en temps réel via `st.status`.
- **Explorateur DynamoDB** : 
    - Visualisation des données.
    - Sélection granulaire des lignes et des colonnes.
    - **Réordonnancement interactif** des colonnes pour l'export.
- **Export CSV** : Format optimisé pour Microsoft Excel (BOM UTF-8, séparateur `;`).
- **Configuration Dynamique** : Onglet dédié pour changer de profil, de région ou de ressources AWS sans modifier les fichiers de config.

## 🛠️ Installation

1. **Cloner le dépôt** (ou copier les fichiers).
2. **Créer un environnement virtuel** :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows: venv\Scripts\activate
   ```
3. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

## ⚙️ Configuration

1. **Fichier `config.yaml`** : Définissez vos valeurs par défaut.
2. **Session Overrides** : Utilisez l'onglet **AWS Config** dans l'application pour changer de contexte à la volée.

## 🏃 Lancement

```bash
streamlit run app.py
```

## 🧪 Tests

```bash
pytest tests/
```
