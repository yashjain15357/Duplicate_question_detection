# Deployment Guide for NLP Question Duplicate Prevention Project

## Problem with SQLite
SQLite stores data in a local file (`questions.db`), which:
- Gets deleted when containers restart
- Cannot be shared across multiple app instances
- Doesn't work on serverless platforms (Heroku, Railway, Vercel)

## Solution: Use PostgreSQL

### Local Development (SQLite)
No configuration needed! The app automatically uses SQLite when `USE_POSTGRES=False`

### Production Deployment

#### Step 1: Choose a Database Provider
Pick one of these free/affordable options:

**Option A: Railway.app** (Recommended - Free tier)
- Free PostgreSQL database included
- Easy Streamlit deployment
- [Go to railway.app](https://railway.app)

**Option B: Render.com**
- Free PostgreSQL tier
- Good for Streamlit apps
- [Go to render.com](https://render.com)

**Option C: Heroku + External DB**
- Requires third-party PostgreSQL (e.g., Heroku Postgres)

#### Step 2: Create PostgreSQL Database
1. Sign up at Railway.app/Render.com
2. Create a new PostgreSQL database
3. Copy your DATABASE_URL (looks like: `postgresql://user:password@host:port/dbname`)

#### Step 3: Configure Your App
Create a `.env` file in your project (or set environment variables in your platform):

```
USE_POSTGRES=True
DATABASE_URL=postgresql://username:password@db.railway.internal:5432/railway
```

#### Step 4: Update requirements.txt
Already updated with `psycopg2-binary` and `python-dotenv`

#### Step 5: Deploy to Streamlit Cloud / Railway / Render

**For Streamlit Cloud (Detailed Steps):**

##### Prerequisites:
- GitHub account (free)
- PostgreSQL database (from Railway.app, Render, or Heroku)
- Your code pushed to a GitHub repository

##### Step-by-Step Deployment:

**1. Prepare Your GitHub Repository**
   - Create a GitHub account at [github.com](https://github.com) if you don't have one
   - Create a new repository (public or private)
   - Push your project files:
     ```bash
     git init
     git add .
     git commit -m "Initial commit: NLP duplicate question prevention app"
     git branch -M main
     git remote add origin https://github.com/yourusername/your-repo-name.git
     git push -u origin main
     ```
   - Verify all files are uploaded: `app.py`, `database.py`, `requirements.txt`, `faiss_indexer.py`, etc.

**2. Create a PostgreSQL Database** (Choose one option)

   **Option A: Railway.app (Easiest - Free tier included)**
   - Go to [railway.app](https://railway.app)
   - Click "Start New Project"
   - Select "Provision PostgreSQL"
   - Railway automatically creates a database and provides `DATABASE_URL`
   - Copy the `DATABASE_URL` (shown in Variables section)
   - Example format: `postgresql://postgres:abc123@db.railway.internal:5432/railway`

   **Option B: Render.com**
   - Go to [render.com](https://render.com)
   - Create account and sign in
   - Click "New +" → "PostgreSQL"
   - Name: `nlp-questions-db`
   - Region: Choose closest to you
   - Wait for database to create (2-3 minutes)
   - Copy the internal database URL
   - Example: `postgresql://nlp_user:password123@dpg-abc.render.internal:5432/nlp_db`

   **Option C: Heroku Postgres (Legacy but works)**
   - Create Heroku account
   - Add PostgreSQL add-on
   - View credentials in Settings
   - Construct URL: `postgresql://username:password@host:port/dbname`

**3. Sign Up for Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Click "Sign up"
   - Choose "Sign up with GitHub"
   - Authorize Streamlit to access your GitHub repositories
   - Accept terms and conditions

**4. Deploy Your App**
   - On Streamlit Cloud dashboard, click "New app"
   - Select:
     - **Repository:** your-username/your-repo-name
     - **Branch:** main (or your default branch)
     - **Main file path:** `app.py`
   - Click "Deploy!"
   - Streamlit will start installing dependencies (this takes 2-5 minutes)
   - Wait for "Your app is ready" message

**5. Add Environment Variables/Secrets** (Critical Step!)
   - Go to your deployed app at `https://share.streamlit.io/yourusername/repo-name`
   - Click "Settings" (hamburger menu → Settings)
   - Click "Secrets"
   - Add your database credentials in the text box:
     ```
     USE_POSTGRES = "True"
     DATABASE_URL = "postgresql://username:password@host:port/dbname"
     ```
   - Click "Save"
   - **Important:** Do NOT commit `.env` to GitHub! Streamlit will use these secrets instead.

**6. Verify Deployment**
   - Wait 1-2 minutes for app to redeploy with new secrets
   - Your app should now show at `https://share.streamlit.io/yourusername/repo-name`
   - Test the app:
     - Submit a test question
     - Verify it appears in the database
     - Try submitting the same question again
     - Confirm duplicate detection works
   - Check logs by clicking "Settings" → "View logs" if there are errors

**7. Update Your App (After Deployment)**
   - Make changes locally
   - Commit and push to GitHub:
     ```bash
     git add .
     git commit -m "Update: fix duplicate detection"
     git push origin main
     ```
   - Streamlit Cloud auto-detects changes and redeploys automatically
   - No need to manually redeploy!

**Troubleshooting Streamlit Cloud Deployment:**

| Problem | Solution |
|---------|----------|
| "ModuleNotFoundError: No module named 'psycopg2'" | Ensure `psycopg2-binary` is in requirements.txt |
| App crashes on startup | Check "View logs" in Settings; likely DATABASE_URL issue |
| Can't connect to database | Verify DATABASE_URL format and firewall settings |
| Environment variables not loading | Use exact names: `USE_POSTGRES` and `DATABASE_URL` |
| App resets questions after restart | Database connection failed; check secrets |
| Secrets not applying | Click "Settings" → "Reboot app" after adding secrets |

**Understanding Streamlit Cloud Architecture:**
- Your code runs on Streamlit's servers (free tier)
- Database runs on separate PostgreSQL server (Railway/Render)
- Secrets are encrypted and stored securely
- No local files persist (hence why we need a real database)
- Each app restart creates a fresh environment
- Data persists in PostgreSQL database across restarts

**Example Full Deployment Flow:**
1. Local development → SQLite (works fine)
2. Create Railway.app PostgreSQL → Get DATABASE_URL
3. Push code to GitHub
4. Deploy to Streamlit Cloud
5. Add secrets (USE_POSTGRES=True, DATABASE_URL=...)
6. Test the app
7. Make changes locally → git push → Auto-redeploys

**For Railway.app:**
1. Connect GitHub account
2. Create new project → Deploy from GitHub
3. Railway auto-detects PostgreSQL in your requirements
4. Add environment variables in project settings
5. Railway provides free DATABASE_URL automatically

**For Render:**
1. Create PostgreSQL database
2. Create new Web Service
3. Connect GitHub
4. Add environment variables
5. Deploy

#### Step 6: Verify Deployment
- Test submitting a question
- Test duplicate detection
- Check logs for errors

## Key Changes Made

1. **requirements.txt** - Added PostgreSQL driver
2. **database.py** - Now supports both SQLite and PostgreSQL
   - Reads `USE_POSTGRES` and `DATABASE_URL` from environment
   - Automatically switches between database types
   - Compatible with existing code

## Environment Variables

| Variable | Local | Production |
|----------|-------|-----------|
| `USE_POSTGRES` | `False` | `True` |
| `DATABASE_URL` | (not needed) | `postgresql://...` |

## Rollback to SQLite
Set `USE_POSTGRES=False` to use local SQLite again

## Troubleshooting

**"No module named psycopg2"**
- Run: `pip install psycopg2-binary`

**Connection timeout errors**
- Check if DATABASE_URL is correct
- Ensure database firewall allows connections
- Verify network connectivity

**Data migration**
If you have existing data in SQLite, export it to PostgreSQL before deploying.

## Next Steps

1. Choose a deployment platform (Railway recommended)
2. Create a PostgreSQL database
3. Set environment variables
4. Deploy your app
5. Test in production
