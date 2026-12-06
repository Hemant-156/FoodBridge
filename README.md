# FoodBridge

FoodBridge is a web app that helps connect people and organizations with surplus food to recipients who can use it. Food donors can publish food listings with pickup details, and recipients can browse local listings and request food. The app guides both sides through sharing contact details, accepting a request, handing over the food, and confirming receipt.

The website is built with **FastAPI**, **SQLite**, and a lightweight HTML/CSS/JavaScript frontend. It is intended as an educational project and local demo.

## Features

- Donor and recipient account registration and login.
- User profiles with role, category, city, address, and contact details.
- Donors can publish food listings with quantity, quality, pickup time, optional notes, and an optional image (up to 2 MB).
- Recipients can browse available listings in their city and request food.
- Donors can share contact details, accept or decline requests, and mark food as handed over.
- Recipients can confirm whether they received the food.
- Account, listing, and request data persists in a local SQLite database.
- Interactive API documentation is available through FastAPI.

## How it works

1. Create an account and choose **Donor** or **Recipient**.
2. Complete your profile with your location and contact details.
3. Donors publish available food; recipients browse listings in their city and submit requests.
4. Donors share contact details and accept or decline requests.
5. After pickup, the donor records the handover and the recipient confirms receipt.

## Run locally on Windows

Requirements: Python 3.10 or later.

1. Open this folder in VS Code.
2. Create and activate a virtual environment in PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, allow it for the current terminal only:

   ```powershell
   Set-ExecutionPolicy -Scope Process RemoteSigned
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start the development server:

   ```powershell
   python -m uvicorn main:app --reload
   ```

   Alternatively, run `run_windows.bat`.

5. Open <http://127.0.0.1:8000>. The API documentation is at <http://127.0.0.1:8000/docs>.

The SQLite database (`foodbridge.db`) is created automatically in the project folder.

## Configuration

The app uses SQLite by default. `DATABASE_URL` can be set to use a different SQLAlchemy-compatible database URL. Set a unique `SESSION_SECRET` before deploying or sharing a running instance; the default development value is not secure for deployment.

For example, in PowerShell:

```powershell
$env:SESSION_SECRET = "replace-with-a-long-random-secret"
python -m uvicorn main:app --reload
```

`.env.example` documents the available settings. The app does not load that file automatically; set environment variables in your shell or deployment environment.

### Deploying on Vercel

Vercel can detect the FastAPI app from the root `main.py` and install packages from `requirements.txt`. Keep the project root as the Vercel root directory and redeploy after pushing changes.

Set a strong `SESSION_SECRET` in the Vercel project environment variables. If `DATABASE_URL` is not set, the app uses `/tmp/foodbridge.db` on Vercel so the function can start. This temporary database is not durable: data can disappear when the function restarts. Configure a persistent database with `DATABASE_URL` before using the deployed app for real accounts or donations.

## Project structure

```text
FoodBridge_FastAPI_SQLite/
├── main.py             # FastAPI app, API routes, and database models
├── templates/
│   └── index.html      # Website interface and browser-side logic
├── static/             # Static assets (kept in Git with .gitkeep)
├── requirements.txt    # Python dependencies
├── run_windows.bat     # Windows setup and launch helper
└── .env.example        # Example configuration (no real secrets)
```

## Current limitations

- Listings are matched by exact city name; recipient pickup distance is saved but is not used for geographic matching.
- Food images are stored in the database as data URLs, which is not suitable for large-scale storage.
- This project is not production-hardened. Before public deployment, configure a strong session secret and HTTPS, and add protections such as CSRF mitigation, rate limiting, email verification, and password recovery.

## License

No license has been specified yet. Ask the repository owner before reusing or distributing this project.
