MannFL AI song-chat, project-grid and screenshot update
Base GitHub commit: 9c0ab7ba3701a520c7445fbbc2180d3752c32879

This is a changes-only package, including the previous expanded project scan and mix measurements. It has not been pushed. Merge its folders into your existing local repository; review changes in GitHub Desktop. Do not replace the repository with this package. Preserve any newer changes you have made since the base commit.

1. Close the running companion. In PowerShell from your repository folder run:
   py -3.13 -m pip install -e ".[desktop]"
   Pillow is newly required for screenshots. Use the same Python environment that starts your companion.
2. Copy the updated FL controller into its installed location:
   Copy-Item -Force "E:\GITHUB\MannFL-AI\integrations\fl-studio\MannFLAI\device_MannFLAI.py" "C:\Users\kshlk\Documents\Image-Line\FL Studio\Settings\Hardware\MannFLAI\device_MannFLAI.py"
   Change paths if your checkout or FL user folder differs. Reload the MIDI controller or restart FL Studio, maintaining your working MIDI port setup.
3. Start the updated Python server from the same environment: py -3.13 -m mannfl_ai.server
   Refresh or reopen the MannFL VST window. The VST3 shell does not need a rebuild if it connects to this server. A frozen standalone executable will need rebuilding to include the updated Python code and Pillow.
4. Review the changes in GitHub Desktop, then commit and push when ready.

See docs/CHAT_WORKFLOW.md for how the icons, references and song chats work. This package is a prototype: local tests used synthetic audio and mocked services, and Windows/FL/Gemini integration requires real-machine testing.
