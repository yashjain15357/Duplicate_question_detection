# NLP Question Project

Flask duplicate-question application using Neon PostgreSQL in production and SQLite only for local legacy migration.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` and `USE_POSTGRES=true` in `.env`, then run:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## Migrate SQLite data to Neon

Place the existing `questions.db` in the project root. The database module loads `.env`, initializes the Neon table, creates a unique text index, and copies unique SQLite questions.

```powershell
python database.py
```

Use the migration repeatedly; existing Neon questions are skipped.

## Vercel deployment

1. Push the project to GitHub.
2. Import it into Vercel.
3. Add environment variables:
   - `USE_POSTGRES=true`
   - `DATABASE_URL=<Neon PostgreSQL connection string>`
   - `SECRET_KEY=<long random secret>`
4. Deploy. `vercel.json` routes requests to `app.py`, and `.vercelignore` excludes large local datasets, `.db`, `.index`, and virtual environments.
5. Verify `/health` returns `{"status": "ok"}`.

Do not put the Neon password in source code or commit `.env`.

## Database behavior

- Production: Neon PostgreSQL
- Local migration source: SQLite `questions.db`
- Duplicate protection: application check plus PostgreSQL unique MD5 expression index (`uq_questions_text_md5`)
- FAISS: optional only and disabled on Vercel
