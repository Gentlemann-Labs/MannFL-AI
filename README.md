# MannFL AI

**A local-first AI co-producer for FL Studio, built under Gentlemann Labs.**

MannFL AI runs its language model locally on your Windows PC using Ollama. It does not require an OpenAI API key, cloud inference account, or per-message API payment.

> **Status: early prototype.** Local Ollama chat and the companion interface are the current focus. The desktop shell is a separate floating window, not a docked FL Studio panel. Live project reading, MIDI write-back, Playlist editing, automation and plugin control are future milestones and are not yet implemented.

## Local AI setup (Windows)

1. Install Ollama for Windows: https://ollama.com/download/windows
2. Open Command Prompt and download the starter model:

   ```powershell
   ollama pull qwen3:4b
   ```

3. Test it:

   ```powershell
   ollama run qwen3:4b
   ```

4. From the MannFL AI repository root:

   ```powershell
   py -m pip install -e ".[desktop]"
   py -m mannfl_ai.desktop
   ```

The app connects to Ollama at `http://127.0.0.1:11434`. Ollama must be running while MannFL AI is in use. The first model download requires internet; subsequent inference can run offline.

Default model: `qwen3:4b`. Change it by setting the Windows user environment variable `MANNFL_AI_MODEL` to another model downloaded locally.

## Cost and privacy

- No OpenAI API, API key, cloud inference, or token billing.
- Ollama and the selected model run on your computer.
- Model downloads use disk space and require internet initially.
- Local inference uses your CPU/GPU, memory and electricity.
- Keep Ollama and MannFL AI bound to localhost unless you intentionally configure a secure network setup.

## Current status

- [x] Local Python companion bridge.
- [x] Local Ollama chat adapter (no cloud provider dependency).
- [x] Optional Windows desktop webview shell.
- [ ] FL Studio connection and capability discovery.
- [ ] Read-only project and Playlist context.
- [ ] MIDI generation and verified write-back.
- [ ] Supported native instrument/effect controls.
- [ ] Playlist, automation and mixer execution.

## Product direction

MannFL AI is intended to become an AI co-producer that can assist with MIDI, sound selection/design, supported plugin controls, Playlist arrangement, automation and mixing. These are product goals, not claims about current functionality. Each operation must be validated against the actual FL Studio interface and tested.

## Safe execution principles

1. Inspect only project information the adapter can reliably access.
2. Generate a structured plan and preview affected tracks, clips, bars and parameters.
3. Ask for approval before project-changing operations.
4. Execute only validated, allowlisted operations—not arbitrary model-generated code.
5. Verify the resulting DAW state and keep an action log.
6. Preserve a recoverable project copy before broad changes where feasible.

## License and disclaimer

MIT License. MannFL AI is independent and is not affiliated with, endorsed by, or sponsored by Image-Line, Ollama or the creators of any included model. FL Studio is a product and trademark of Image-Line.
