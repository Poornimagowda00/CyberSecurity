# CYBER TWIN AI

A local cybersecurity digital twin research prototype built with React, FastAPI, SQLite, scikit-learn and XGBoost.

## Features

- JWT-authenticated dashboard and role-aware API
- Virtual network asset inventory and topology view
- Reproducible synthetic threat simulations
- Random Forest threat classification
- Isolation Forest anomaly detection
- XGBoost risk classification
- Transparent asset risk formula
- Incident and recommendation workflows
- Local rule-based cybersecurity assistant
- Model metrics, experiment APIs and report generation

## Run locally

Open the complete website in Chrome with Windows PowerShell:

```powershell
cd "C:\Users\sanik\OneDrive\Desktop\software project"
.\start.ps1
```

This launches the backend, frontend, and Chrome automatically.

Start the services manually:

Backend:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Demo login: `admin@cybertwin.ai` / `admin123`

API documentation: `http://127.0.0.1:8000/docs`

## GitHub one-click push

The application includes a GitHub Push page with real Git CLI operations:

1. Open `http://127.0.0.1:5173/github`.
2. Click `Initialize Git` if needed.
3. Enter an existing HTTPS or SSH GitHub repository URL.
4. Click `Connect Repository`.
5. Review changed files and secret warnings.
6. Enter a commit message and confirm the upload checkbox.
7. Click `Commit Changes`, then `Push to GitHub`.

Authentication uses Git Credential Manager or SSH keys configured outside the project. Tokens and passwords are never stored in frontend or backend source code. No force-push or automatic remote overwrite is performed.

GitHub push is intentionally not considered successful until Git reports a successful push and the origin remote exists.

For explicit automatic synchronization, run:

```powershell
.\sync.ps1 -Mode Automatic -ApprovedBranch main -DelaySeconds 10
```

Automatic mode requires an explicit launch, checks the approved branch, scans changed files for secrets, never force-pushes, and stops on merge or remote divergence. Manual mode is the default and requires typing `PUSH` before publication.

## Data and model methodology

The system trains on a reproducible synthetic dataset when the backend starts. This avoids requiring public dataset downloads or paid APIs. It does not claim to use a real public dataset until one is added and measured. Random Forest, Isolation Forest and XGBoost models are persisted under `trained_models/`.

Risk is calculated as:

`Risk Score = Threat Likelihood × Impact × 100`

Impact combines asset criticality and vulnerability severity with an optional configured impact value.

## Docker deployment

Deploy all containers locally:

```powershell
cd "C:\Users\sanik\OneDrive\Desktop\software project"
.\deploy.ps1
```

Manual Docker deployment:

```powershell
docker compose up --build -d
```

Chrome URLs:

- Frontend: `http://localhost:5173`
- API documentation: `http://localhost:8000/docs`

Stop Docker containers:

```powershell
.\stop.ps1
```

## Tests

```powershell
cd backend
python -m pytest tests
```
