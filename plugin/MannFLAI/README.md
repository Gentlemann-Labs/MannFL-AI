# MannFL AI VST3 window — experimental source

This JUCE VST3 effect is a pass-through audio plugin whose editor opens the local MannFL AI dashboard in an FL Studio plugin window. It does not capture audio from the plugin bus; the Python companion uses Windows output loopback for the recorder. It is a floating plugin window, not a native docked FL sidebar. The Python companion must already run at http://127.0.0.1:8765. If the app starts later, click Reload dashboard.

The source has NOT been built or verified in Windows or FL Studio in this environment. Do not add an untested binary to valuable sessions. This project uses JUCE 8; review JUCE's applicable license before distribution: https://juce.com/get-juce/.

## Build with GitHub Actions

Commit all changed files and push to GitHub. From Actions, manually run `Build MannFL AI VST3 (experimental)` on the desired branch. If successful, download the `MannFL-AI-Windows-VST3` artifact. GitHub Actions must be enabled. A successful build does not prove FL Studio compatibility.

## Local Windows build

Requires Visual Studio C++ build tools, CMake 3.22+, Git, NuGet, the WebView2 Runtime, and internet access for JUCE. For example in PowerShell from the repository root:

```
nuget install Microsoft.Web.WebView2 -Version 1.0.2957.106 -OutputDirectory "$env:TEMP\mannfl-webview2"
cmake -S plugin/MannFLAI -B build-vst -A x64 "-DJUCE_WEBVIEW2_PACKAGE_LOCATION=$env:TEMP\mannfl-webview2"
cmake --build build-vst --config Release --target MannFLAIPlugin_VST3
```

After a successful build, copy the complete MannFL AI.vst3 bundle (including Contents) from the build's VST3 output into a user plugin folder, scan it using FL Studio Plugin Manager, then open the effect in a mixer slot. Keep the Python companion running with `py -3.13 -m mannfl_ai.server` and loopMIDI active. The plugin's signal processing is pass-through; it doesn't modify sound or require placement on the master for the recorder.
