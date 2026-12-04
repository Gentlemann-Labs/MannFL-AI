# Phase 2: Local companion bridge

## Requirements
- Windows 10 or 11
- Python 3.10 or newer

No third-party runtime packages are required.

## Install and run
1. Open the MannFL-AI repository folder in File Explorer.
2. Click the address bar, type `cmd`, and press Enter.
3. Run:

   ```powershell
   py -m pip install -e .
   py -m mannfl_ai.server
   ```

4. Keep the terminal window open.
5. Open http://127.0.0.1:8765 in your browser.

You should see the MannFL AI companion dashboard and a running status.

## Test
The dashboard includes a test-message box. The bridge echoes the text and clearly states that AI responses are not enabled.

The health endpoint is http://127.0.0.1:8765/health and the empty project context is at http://127.0.0.1:8765/api/v1/context.

## Run unit tests
From the repository root:

```powershell
py -m pip install -e .
py -m unittest discover -s tests
```

## Stop
Press Ctrl+C in the terminal.

## Limitations and safety
The bridge binds only to `127.0.0.1`. It does not connect to FL Studio, scan files, inspect projects, generate MIDI, call an AI provider, or modify projects. Do not expose this development server to the internet or change its bind address.
