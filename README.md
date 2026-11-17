# NLP Project

A Streamlit app for duplicate question detection using SQLite storage and an optional FAISS similarity index.

## Run locally

1. Create and activate your virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   streamlit run app.py
   ```

## Streamlit Cloud deployment

- Set the app entry point to `app.py`.
- Keep `requirements.txt` in the repository root of the deployed app folder.
- Do not rely on committing generated files like `questions.db` or `questions.index`.
- If you want persistent data across deployments, use an external database instead of local SQLite.

## Database strategy

### Good for local development
- SQLite is fine for your laptop.
- Keep `questions.db` out of GitHub because it is generated data.
- Rebuild it locally from your CSV files when needed.

### Best for Streamlit Cloud / production
- Use PostgreSQL, Supabase, or another hosted database.
- Local SQLite on Streamlit Cloud is temporary and can reset when the app restarts.
- For a public demo, SQLite is okay if you only need a lightweight, non-persistent prototype.

## Generated files

The app may create:
- `questions.db`
- `questions.index`

These are intentionally ignored by Git because they are generated artifacts.
