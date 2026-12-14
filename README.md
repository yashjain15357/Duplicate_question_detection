# Duplicate Question Detection

A Flask-based duplicate question detection web application. It combines exact database matching, FAISS similarity retrieval, GloVe word embeddings, engineered text features, and an XGBoost reranker.

## Live demo

[Open the deployed application](https://duplicate-question-detection-rmlr8ixvy-jainy9089-4487s-projects.vercel.app/)

## Features

- Submit a question to the database.
- Reject exact duplicate questions using SQLite or PostgreSQL.
- Search for 10 similar questions using FAISS.
- Retrieve 20 candidate questions from FAISS and rerank them with XGBoost.
- Display candidate FAISS similarity scores and duplicate probabilities.
- Store accepted questions and update the FAISS index.
- Support SQLite locally and PostgreSQL through environment variables.

## Detection workflow

```text
User question
    |
    v
Normalize whitespace and text
    |
    v
Exact database match check
    |
    | if not found
    v
Generate 384-dimensional hash vector
    |
    v
Search top 20 FAISS candidates
    |
    v
Generate GloVe 300D vector for input question
Generate GloVe 300D vector for candidate question
Add 21 engineered text features
    |
    v
XGBoost receives 621 features
    |
    v
If probability >= 0.75: duplicate
Otherwise: accept and save
```

The exact SQL lookup is the fastest duplicate check. FAISS and XGBoost are used for semantically or lexically similar questions that are not exactly equal.

## Machine-learning model

### Model files

- `xgbmodel.pkl`: retrained 621-feature XGBoost classifier.
- `preprocessing_assets.pkl`: GloVe vectors, stopwords, and contraction mappings.
- `train_assets_reranker.py`: retrains the 621-feature model.

The held-out evaluation for the retrained model was:

| Metric | Score |
|---|---:|
| Accuracy | 80% |
| Duplicate precision | 77% |
| Duplicate recall | 85% |
| Duplicate F1 | 81% |

These metrics are based on a balanced training sample and a held-out test split. Production accuracy may vary.

## FAISS index

`faiss_indexer.py` contains the FAISS implementation:

- 384-dimensional hash vectors.
- `IndexFlatIP` with inner-product similarity.
- `IndexIDMap` to associate vectors with database IDs.
- Persistent index stored in `questions.index`.
- Local database currently contains 50,000 questions.

FAISS candidates are reranked by XGBoost rather than being considered duplicates only from a similarity score.

## Project structure

```text
app.py                         Flask application and routes
database.py                    SQLite/PostgreSQL database operations
faiss_indexer.py               FAISS index creation, sync, and search
features.py                    21 engineered question-pair features
reranker.py                    GloVe and XGBoost reranking logic
train_assets_reranker.py       621-feature model training
train_reranker.py              Legacy 21-feature training script
preprocessing_assets.pkl       GloVe and preprocessing assets
xgbmodel.pkl                   Current trained XGBoost model
preprocessing.ipynb            Original data preprocessing experiments
colab_preprocessing.ipynb      Colab training and model creation notebook
templates/index.html           Web interface
static/css/style.css           Frontend styling
questions.db                   Local SQLite database
questions.index                Generated FAISS index
```

## Local setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd <project-folder>
```

### 2. Create a virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Flask app

```bash
python app.py
```

Open:

```text
http://localhost:5000
```

## Environment variables

Optional PostgreSQL configuration:

```text
USE_POSTGRES=True
DATABASE_URL=postgresql://user:password@host:5432/database
SECRET_KEY=your-secret-key
PORT=5000
```

If PostgreSQL variables are not set, the app uses `questions.db`.

## Retrain the XGBoost model

Run only when retraining is needed:

```bash
python train_assets_reranker.py
```

This script:

- Reads `data/train.csv`.
- Balances the duplicate and non-duplicate classes.
- Generates GloVe and engineered features.
- Trains an XGBoost classifier.
- Overwrites `xgbmodel.pkl`.

Do not run it during normal app requests or startup.

## Docker

Build and run:

```bash
docker build -t duplicate-question-app .
docker run -p 5000:5000 -e PORT=5000 duplicate-question-app
```

Docker Compose can run an app container and PostgreSQL container, but the current compose file should be checked because it also contains an outdated Streamlit command for this Flask app.

## Deployment notes

- SQLite and `questions.index` are generated artifacts and are not suitable as long-term serverless storage.
- Vercel serverless deployments have limited persistent storage and package/memory constraints.
- The GloVe preprocessing asset is approximately 491 MB.
- For reliable production deployment, use PostgreSQL or another hosted database and persistent object storage for the assets and FAISS index.
- Render, Railway, or Docker-based hosting are generally more suitable for this current architecture.

## Limitations

- FAISS candidate retrieval currently uses hash vectors rather than GloVe vectors.
- The GloVe asset is large and may cause slow cold starts.
- SQLite changes can be lost in ephemeral deployment environments.
- XGBoost probability is a reranking score; the 0.75 threshold should be tuned using live validation data.

## License

Add the project license here before public distribution.
