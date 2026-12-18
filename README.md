# Earthquake Monitor

A Streamlit dashboard for exploring recent earthquake activity from the USGS and managing private earthquake records. Users create an account, sign in with a bcrypt protected password, view a magnitude summary and event table, then create, update, or delete their own SQLite records.

## Features

- Reads and validates the local USGS earthquake snapshot in `DATA/raw.csv`.
- Shows event count, largest magnitude, tsunami flagged count, a magnitude distribution chart, and a filterable magnitude range.
- Provides account registration and login. Passwords are stored as bcrypt hashes, never as plain text.
- Stores user managed records in SQLite. Each create, read, update, and delete query is scoped to the signed in user's ID.
- Includes a script to refresh the CSV from the public USGS feed for the latest 30 days.

## Requirements

- Python 3.10 or later
- Internet access only when refreshing data from USGS; the dashboard itself uses the included CSV snapshot

## Install

From the repository root, create and activate a virtual environment, then install dependencies.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

## Run the app

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. Create an account using a username of 3–40 characters and a password of at least 8 characters. After signing in, use the sidebar to switch between the dashboard and your private records. The SQLite database and tables are created automatically the first time the app runs.

## Refresh the earthquake data

The repository includes a CSV snapshot, so no network call is needed to start the app. To download the latest 30 days of USGS events and replace the snapshot, run:

```powershell
python fetch_data.py
```

The script requests USGS GeoJSON, extracts time, location, magnitude, depth and tsunami status, drops incomplete rows, then writes `DATA/raw.csv`. If the API is unavailable, keep using the existing snapshot and try again later.

## Tests

Run the automated unit tests from the repository root:

```powershell
python -m unittest discover -s tests -v
```

The tests cover bcrypt hashing and password checks, account creation and login, duplicate usernames, and record create/read/update/delete operations. They also check that one account cannot change or delete another account's records. Tests use a temporary SQLite database and do not change the local app database.

## Project structure

```text
app.py                 Streamlit screens, session state, charts and form handling
load_data.py           EarthquakeData class: CSV loading and validation
fetch_data.py          EarthquakeDataFetcher class: USGS download and CSV refresh
app_model/
  db.py                SQLite connection and schema setup
  schema.py            bcrypt registration and login
  records.py           Parameterised record CRUD operations
DATA/
  raw.csv              Public earthquake data snapshot used by the app
tests/
  test_app_model.py    Authentication and database unit tests
requirements.txt       Python dependencies
.gitignore             Excludes local databases, credentials and environments
```

## Data, privacy and secrets

`DATA/raw.csv` contains public USGS observations. The local `DATA/app.db` contains account names, bcrypt password hashes, and user managed records; it is excluded from Git and should remain private. The legacy `DATA/users.txt` file is also excluded from Git. Do not commit `.env` files, passwords, API keys, or Streamlit secrets. This application does not require an API key for the public USGS feed.

For a hosted deployment, configure any future credentials through the hosting provider's secret manager (for Streamlit Community Cloud, its app secrets settings) and never put secrets in source code. The current app can run without secrets, but its SQLite database is local to its runtime, so a hosted instance should use persistent storage before relying on it for long term user data.
