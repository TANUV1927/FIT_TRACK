# FitTrack — deployable web application

A multi-user fitness tracker built with Python Flask, SQLAlchemy and PostgreSQL. Each person can create an account, sign in, record walking/running/cycling sessions, view history, and set a daily goal. User records are private to their account.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run `python -m venv .venv` and activate it.
4. Run `pip install -r requirements.txt`.
5. Run `python app.py`.
6. Visit http://127.0.0.1:5000 and create an account.

Without DATABASE_URL, the app uses a local SQLite database for easy testing. Set DATABASE_URL to a PostgreSQL connection string for production.

## Publish online and share access (Render)
1. Create a GitHub account and a new repository named `fittrack`.
2. Upload all files in this folder to that repository.
3. Sign in to Render and choose **New + → Blueprint**.
4. Connect your GitHub repository. Render reads `render.yaml` and creates the web service and PostgreSQL database.
5. Wait for deployment. Render gives you a public `https://...onrender.com` URL.
6. Share that URL with classmates/users. They can register their own accounts.

## Important before public launch
- Set a strong, unique SECRET_KEY in the hosting dashboard.
- Enable HTTPS (Render provides it for its public URL).
- Add CSRF protection, email verification, password reset, rate limiting and backups before production use.
- Calorie values are rough estimates, not medical measurements.
- Free hosting/database availability and limits can change.
