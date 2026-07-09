# Kassi 💰

Bot WhatsApp de caisse simple pour les vendeurs informels en Afrique de l'Ouest (Togo).

Kassi permet aux vendeurs d'enregistrer leurs ventes et dépenses via WhatsApp, de consulter leur bilan en temps réel, et de mettre automatiquement 5% de chaque vente de côté en épargne.

---

## Fonctionnalités

| Commande | Action |
|---|---|
| `2500` | Enregistre une vente de 2 500 FCFA |
| `depense 1000 tomates` | Enregistre une dépense de 1 000 FCFA avec note |
| `solde` | Affiche le bilan du jour |
| `historique` | Les 10 dernières transactions |
| `epargne` | Total d'épargne cumulée |
| `aide` | Liste des commandes |
| `je m'appelle Adjoa` | Enregistre ton prénom |

**Épargne automatique :** 5% de chaque vente est automatiquement mis de côté.

**Bilan du soir :** Chaque jour à 20h (heure d'Abidjan), chaque vendeur actif reçoit un bilan automatique.

---

## Lancement en local

### Prérequis

- Python 3.11+
- Un compte Meta for Developers avec une application WhatsApp Business

### 1. Cloner et installer

```bash
git clone <votre-repo>
cd kassi
python -m venv venv
source venv/bin/activate       # Linux/macOS
# ou : venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### 2. Configurer l'environnement

```bash
cp .env.example .env
```

Remplir `.env` avec vos valeurs :

```
WHATSAPP_TOKEN=      # Token d'accès de votre app Meta
PHONE_NUMBER_ID=     # ID du numéro WhatsApp Business
VERIFY_TOKEN=kassi_verify_token_2024  # Token de vérification webhook (choisissez-en un)
DATABASE_URL=sqlite:///./kassi.db
SAVINGS_RATE=0.05
DAILY_SUMMARY_HOUR=20
TIMEZONE=Africa/Abidjan
```

### 3. Lancer le serveur

```bash
python main.py
# ou
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Le serveur démarre sur `http://localhost:8000`.

### 4. Exposer en local avec ngrok (pour les tests)

```bash
ngrok http 8000
```

Copier l'URL HTTPS fournie par ngrok (ex: `https://abc123.ngrok.io`).

### 5. Configurer le webhook Meta

1. Aller sur [developers.facebook.com](https://developers.facebook.com)
2. Votre App → WhatsApp → Configuration
3. URL du webhook : `https://abc123.ngrok.io/webhook`
4. Token de vérification : la valeur de `VERIFY_TOKEN` dans votre `.env`
5. S'abonner à l'événement **messages**

---

## Déploiement sur Railway

### 1. Créer un projet Railway

```bash
npm install -g @railway/cli
railway login
railway init
```

### 2. Configurer les variables d'environnement

Dans le dashboard Railway (ou via CLI) :

```bash
railway variables set WHATSAPP_TOKEN=votre_token
railway variables set PHONE_NUMBER_ID=votre_phone_number_id
railway variables set VERIFY_TOKEN=kassi_verify_token_2024
railway variables set DATABASE_URL=sqlite:///./kassi.db
railway variables set SAVINGS_RATE=0.05
railway variables set DAILY_SUMMARY_HOUR=20
railway variables set TIMEZONE=Africa/Abidjan
```

### 3. Créer un Procfile

```
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

### 4. Déployer

```bash
railway up
```

L'URL publique fournie par Railway sera votre URL de webhook.

> **Note :** Pour la production, préférez PostgreSQL (Railway le propose nativement). Remplacez `DATABASE_URL` par la connection string PostgreSQL et ajoutez `psycopg2-binary` dans `requirements.txt`.

---

## Déploiement sur Render

1. Créer un nouveau **Web Service** sur [render.com](https://render.com)
2. Connecter votre dépôt GitHub
3. Configurer :
   - **Build Command :** `pip install -r requirements.txt`
   - **Start Command :** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Ajouter les variables d'environnement dans l'onglet "Environment"
5. Déployer

---

## Structure du projet

```
kassi/
├── .env.example             # Variables d'environnement (modèle)
├── requirements.txt         # Dépendances Python
├── README.md
├── main.py                  # Point d'entrée FastAPI + planificateur
├── config.py                # Lecture des variables d'environnement
├── database/
│   ├── connection.py        # Setup SQLite + SQLAlchemy
│   └── models.py            # Modèles : Vendor, Transaction, SavingsLog
├── whatsapp/
│   ├── client.py            # Envoi de messages via Meta Cloud API
│   └── webhook.py           # Réception et vérification des webhooks
├── handlers/
│   ├── parser.py            # Analyse des messages entrants
│   └── logic.py             # Logique métier : ventes, dépenses, épargne
└── scheduler/
    └── daily_summary.py     # Bilan automatique du soir (20h)
```

---

## Obtenir vos credentials Meta

1. Créer une app sur [developers.facebook.com](https://developers.facebook.com)
2. Ajouter le produit **WhatsApp**
3. Dans **API Setup** :
   - Copier le **Temporary access token** → `WHATSAPP_TOKEN`
   - Copier le **Phone number ID** → `PHONE_NUMBER_ID`
4. Pour la production, générer un token permanent via un compte Business Manager

---

## Licence

MIT
Espoir