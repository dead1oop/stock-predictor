# Stock Predictor

Flask-based stock analysis app that fetches market data from Yahoo Finance and generates a simple technical signal (`BUY` / `HOLD` / `SELL`).

## Features

- Analyze stock ticker with `POST /analyze`
- Basic frontend served by Flask (`/`, `/style.css`, `/script.js`)
- Auto-tries common Indian ticker suffixes (`.NS`, `.BO`) if not provided

## Local Setup

1. Install Python 3.11+.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python app.py
```

4. Open:
- `http://127.0.0.1:5000/`

## API Usage

### Health / Frontend

- `GET /`

### Analyze Stock

- `POST /analyze`
- Body (JSON):

```json
{
  "ticker": "AAPL",
  "period": "1y"
}
```

Example tickers:
- US: `AAPL`, `MSFT`, `TSLA`
- India: `RELIANCE.NS`, `TCS.NS`, `SBIN.NS`

## Deploy on Render

This repo includes:
- `requirements.txt`
- `render.yaml`

### Option 1: Blueprint (Recommended)

1. Push this project to GitHub.
2. Go to [Render Dashboard](https://dashboard.render.com/) -> **New** -> **Blueprint**.
3. Connect your repo and select this project.
4. Render uses:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`

### Option 2: Manual Web Service

1. Go to **New** -> **Web Service**.
2. Connect your repo.
3. Set:
   - Environment: `Python`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`

## Notes

- Render provides `PORT` automatically; `app.py` is configured to use it.
- Free-tier Render services may sleep after inactivity.

## Troubleshooting

- `No data found for ticker`:
  - Try a valid Yahoo Finance symbol (`AAPL`, `MSFT`).
  - For Indian stocks, use suffixes like `RELIANCE.NS` or `TCS.NS`.
  - The app auto-tries `.NS` and `.BO` for bare symbols, but explicit ticker is most reliable.

- `ModuleNotFoundError` when running locally:
  - Reinstall dependencies with `pip install -r requirements.txt`.
  - Ensure Cursor/terminal is using the same Python interpreter where packages are installed.

- Render build fails:
  - Confirm `requirements.txt` is committed.
  - Confirm service start command is `gunicorn app:app`.
  - Check Render logs for dependency compile failures and retry deploy.

- App works locally but not on Render:
  - Ensure the entry file is `app.py` and Flask app variable is named `app`.
  - Verify your service is not sleeping on free tier (first request can be slow).
