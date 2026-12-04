# Google Gemini cloud setup (Windows)

## 1. Create an API key

1. Open https://aistudio.google.com/apikey
2. Sign in with your Google account.
3. Create an API key for a Google AI Studio project.
4. Copy the key. Treat it like a password.

Google's getting-started guide: https://ai.google.dev/gemini-api/docs/get-started

## 2. Configure MannFL AI

From the MannFL AI repository root in PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

Replace the placeholder value:

```dotenv
GEMINI_API_KEY=your_actual_key
MANNFL_AI_GEMINI_MODEL=gemini-2.5-flash
```

Save and close Notepad. Do not include quotes unless needed, and do not add spaces around the `=`.

The `.env` file is excluded by `.gitignore`. Never commit it or send it to anyone.

## 3. Install and launch

```powershell
py -m pip install -e ".[desktop]"
py -m mannfl_ai.desktop
```

The desktop window opens and starts a local bridge at `127.0.0.1:8765`. Gemini inference is sent to Google's API over HTTPS.

To run without the desktop window:

```powershell
py -m mannfl_ai.server
```

Then open http://127.0.0.1:8765.

## 4. Verify

Open http://127.0.0.1:8765/health. Expected fields include:

- `status`: `ok`
- `ai_provider`: `google_gemini`
- `model`: `gemini-2.5-flash`

Send a normal chat prompt through the app. If Gemini rejects the key, check that it was copied correctly and the Gemini API is enabled for the AI Studio project.

## Troubleshooting

- `Gemini API key is missing`: confirm `.env` is in the repository root (same level as `pyproject.toml`) and contains `GEMINI_API_KEY=...`.
- HTTP 400/403: check key validity, API access and project configuration.
- HTTP 429: free-tier rate limit/quota reached. Wait for reset and review current usage in AI Studio.
- Network error: check internet access, firewall and proxy settings.

## Important free-tier note

Google's free tier is available only for eligible models and is subject to quotas/rate limits. Google also indicates that content submitted on the free tier may be used to improve its products. Review the current terms and pricing at https://ai.google.dev/gemini-api/docs/pricing before sending sensitive content.
