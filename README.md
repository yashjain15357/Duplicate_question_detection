# Duplicate Question Detection

A Flask web application that prevents duplicate questions from being stored in a PostgreSQL database. The application accepts a question, normalizes it, checks it against existing records, and displays the latest saved questions.

## Live Demo

[Open the live project](https://duplicate-question-detection-weld.vercel.app/)

### Application Preview

![Duplicate Question Detection home page](demo_image/Screenshot%202026-12-13%20152746.png)

![Duplicate Question Detection duplicate detection](demo_image/Screenshot%202026-12-13%20152810.png)

## Features

- Submit questions through a simple web form
- Automatically remove extra spaces in submitted text
- Detect duplicate questions before insertion
- Save unique questions in Neon PostgreSQL
- Display the ten most recently added questions
- Return database health status through `/health`
- Use SQLite only as a local migration source
- Deploy the Flask application on Vercel

## How the Project Works

1. A user enters a question in the web interface.
2. Flask receives the submitted form data.
3. The application normalizes whitespace in the question.
4. `database.py` checks whether the normalized question already exists.
5. If it is new, the question is inserted into the PostgreSQL `questions` table.
6. PostgreSQL's unique MD5 expression index provides database-level duplicate protection.
7. The application reloads the ten newest questions and displays them on the page.
8. Submitting the same question again returns a duplicate warning and does not create another record.

## Application Workflow

```text
Browser
   |
   | POST / question
   v
Flask Application (app.py)
   |
   | Normalize question
   v
Database Functions (database.py)
   |
   | Check existing question
   v
Neon PostgreSQL
   |
   | Insert if unique / reject if duplicate
   v
Flask renders result and recent questions
```

## Database Workflow

- **Vercel production:** Neon PostgreSQL
- **Local development:** PostgreSQL through the `DATABASE_URL` environment variable
- **Legacy migration:** SQLite `questions.db`

The `questions` table contains:

- `id` — PostgreSQL serial primary key
- `question_text` — question text

The application creates a unique MD5 expression index on `question_text`. This prevents duplicate rows even when two insert requests arrive concurrently.

## Technology Stack

- Python
- Flask
- PostgreSQL
- Neon
- psycopg2
- python-dotenv
- HTML and CSS
- Vercel

## Project Structure

```text
app.py                 Flask routes and web request handling
database.py            Neon PostgreSQL and SQLite migration functions
requirements.txt       Python dependencies
vercel.json            Vercel Python deployment configuration
.env.example           Example local environment variables
templates/index.html   Application page template
static/css/style.css   Application styling
demo_image/            Screenshots used in project documentation
```

## Local Setup

### 1. Clone the repository

```powershell
git clone https://github.com/yashjain15357/Duplicate_question_detection.git
cd Duplicate_question_detection
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Set these values in `.env`:

```text
USE_POSTGRES=true
DATABASE_URL=your_neon_postgresql_connection_string
SECRET_KEY=your_long_random_secret
```

Do not commit `.env` or expose database credentials in source code.

### 5. Start the application

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## Database Health Check

The health endpoint is available at:

```text
/health
```

A successful response is:

```json
{"status":"ok"}
```

## SQLite to Neon Migration

If the local `questions.db` file contains existing questions, migrate them to Neon:

```powershell
python database.py
```

The migration:

- Initializes the PostgreSQL table
- Reads questions from local SQLite
- Normalizes and removes empty values
- Copies questions in batches
- Skips duplicate questions already present in Neon

## Vercel Deployment

1. Push the project to GitHub.
2. Import the repository into Vercel.
3. Add these environment variables:
   - `USE_POSTGRES=true`
   - `DATABASE_URL=<Neon PostgreSQL connection string>`
   - `SECRET_KEY=<long random secret>`
4. Deploy the project.

Vercel executes `app.py` according to `vercel.json`. SQLite and FAISS files are not suitable as persistent Vercel storage; Neon PostgreSQL is the production database.

## Repository Files to Keep Private

The `.gitignore` file excludes:

- `.env` and environment secret files
- SQLite databases
- Database dumps
- Python virtual environments
- Python caches
- Large generated data files

## License

Add a license to the repository if this project will be shared publicly.
