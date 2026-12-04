# Local AI runtime (Ollama)

MannFL AI uses Ollama as its local inference runtime. No OpenAI SDK, API key or cloud API request is needed.

## Install

Download Ollama for Windows from https://ollama.com/download/windows. Ollama runs locally and exposes its API on `http://127.0.0.1:11434`.

Pull the starter model:

```powershell
ollama pull qwen3:4b
```

Test it:

```powershell
ollama run qwen3:4b
```

## Run MannFL AI

```powershell
py -m pip install -e ".[desktop]"
py -m mannfl_ai.desktop
```

The companion talks to Ollama over localhost. Keep Ollama running while using MannFL AI.

## Configure a different local model

Set Windows user environment variable `MANNFL_AI_MODEL` to a model already downloaded with Ollama. The default is `qwen3:4b`.

Optional Ollama endpoint override: `MANNFL_AI_OLLAMA_URL`. Keep it on loopback for the default local-only security model.

## Hardware note

Ollama supports NVIDIA GPUs including RTX 3050, subject to a compatible driver. Actual speed and GPU offload depend on the laptop's VRAM capacity, free memory, context length and other running applications. The 4B Q4 model is a sensible starting point, not a guarantee of full GPU residency. Check `ollama ps` after loading the model to see whether it is using GPU or CPU/mixed execution.

## Cost and offline use

No per-request fee is charged by MannFL AI or Ollama for local inference. Initial Ollama/model downloads need internet access. After downloads, prompts can be processed locally without internet. Hardware power use and disk space still apply.
