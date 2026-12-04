# Phase 3: OpenAI-powered chat

## What this adds
- OpenAI Responses API through the official Python SDK
- API key read only by the local Python process from `OPENAI_API_KEY`
- Configurable model using `MANNFL_AI_MODEL` (default: `gpt-5-mini`)
- In-memory conversation history for the current server run
- Friendly messages for missing keys, invalid keys, quota/rate-limit errors and service issues

## Configure the API key on Windows

1. Open Start and search for **Edit environment variables for your account**.
2. Open it, then under **User variables**, select **New**.
3. Variable name: `OPENAI_API_KEY`
4. Variable value: paste your secret API key.
5. Click OK in each window.
6. Close any open Command Prompt/PowerShell windows and open a new one. Environment variables are read when the process starts.

Optional model override:
- Variable name: `MANNFL_AI_MODEL`
- Variable value: `gpt-5-mini` (default)

Never put the key in source code, `.env` committed to Git, browser JavaScript, screenshots, chat messages, or GitHub.

## Verify without revealing the key

Open a new Command Prompt and run:

```powershell
py -c "import os; print('API key configured' if os.getenv('OPENAI_API_KEY') else 'API key missing')"
```

This prints only whether the variable exists, not its value.

## Install and run

From the project root:

```powershell
py -m pip install -e .
py -m mannfl_ai.server
```

Open http://127.0.0.1:8765.

## Cost and account notes

API usage is billed separately from a ChatGPT subscription. Check your API billing and usage limits in the OpenAI Platform before testing. The first successful chat message makes an API request.

## Limitations

- Conversation history is held in memory and resets when the server stops.
- No FL Studio project context, MIDI generation, or project modification is connected yet.
- The bridge listens only on `127.0.0.1`; do not expose it to the public internet.
