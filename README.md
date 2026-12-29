# PriceWatch India 1.1 AI integration

This package starts with your uploaded original `background.js`, `prices.js`, popup and CSS. The original Yahoo Finance, Gold API, Chrome alarms, notifications, manual alerts and pause/delete features are retained. New AI functions are isolated in `extension/ai.js` and a local Flask backend.

## Setup on Windows
1. Extract the ZIP to a permanent folder.
2. Open PowerShell in the `backend` folder.
3. `py -m venv .venv`
4. `.venv\Scripts\python.exe -m pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and replace `PASTE_YOUR_KEY_HERE` with your Gemini API key. Never share or commit `.env`.
6. `.venv\Scripts\python.exe app.py` (leave it running).
7. In Chrome open `chrome://extensions`, enable Developer mode, click **Load unpacked**, select this package's `extension` folder. To avoid two separate copies of PriceWatch running simultaneously, disable your old installation first. Your old extension's stored alerts are not automatically transferred to a new extension ID.
8. Enter `Alert when TCS.NS goes above 4500` in the AI section. Confirm the parsed alert. Use **Refresh now** to fetch a live provider quote. Use **Stream watchlist summary** to summarize the latest stored quote snapshots.

## Important behavior
- Existing automatic price polling and notifications are unchanged.
- The AI model does not fetch prices. It interprets user instructions and summarizes the quote snapshots collected by the original extension.
- Stock tickers must specify `.NS` or `.BO`; no guessing exchange suffixes.
- Gold thresholds are INR per gram, silver INR per kilogram, consistent with the original extension. The AI parser cannot independently verify units, so confirm the price basis before saving.
- AI output is schema-validated; one retry is made with validation feedback. Alerts require explicit user confirmation.
- Streaming shows partial JSON while arriving and displays the final summary only after validation.
- The local backend is restricted to 127.0.0.1. Keep the API key out of the extension. Use only on a network where your organization permits external Gemini API access.

## Evaluation
The backend contains `evaluate.py`, a 20-case baseline across `gemini-2.5-flash` and `gemini-2.5-flash-lite`. It requires actual API access. The script outputs `results.csv` with success, first/final valid JSON, latency and token counts. The USD cost estimate needs current **model-specific** rates (the script currently accepts one pair of rates for both models, so update that before presenting a cost comparison). No real API benchmark has been run here. See original README for provider caveats.
