MannFL AI installer path, locked-file guidance and icon update

Source-only update for the existing One-Click Installer Source / Compact Grid update. Merge files into your existing repository and review in GitHub Desktop. No code has been pushed or signed.

The installer now uses the standard 64-bit system VST3 path: C:\Program Files\Common Files\VST3. This requires administrator approval. The bundled companion remains per-user at %LOCALAPPDATA%\MannFLAI\Companion. Existing previously-installed user VST3 copies are not removed automatically; after validating the new version, handle duplicates manually if needed.

Before updating: save work, choose Stop companion for update in MannFL AI settings if available, close FL Studio, and end any remaining MannFLAI-Bridge.exe in Windows Task Manager. The installer now enables Windows Restart Manager to detect in-use files and may ask to close applications. It does not force-close or automatically restart them. Detection and locking behavior still require Windows testing.

Installer AppPublisher and VersionInfoCompany specify Gentlemann Labs, and the setup EXE/companion include a new icon. Windows may still show Unknown publisher because these builds are unsigned. A trusted code-signing certificate and signing workflow would be required for a verified publisher; this package does not include credentials or a signing certificate. The icon is added to the installer and companion executable, not automatically to FL Studio's Plugin Picker.

Push using GitHub Desktop, run Build MannFL AI Windows installer (experimental), download the artifact, and run setup. Source/static checks passed; actual Windows CI build, installer behavior and VST loading were not tested in this environment. Existing loopMIDI setup and a valid Gemini key remain necessary for project metadata and AI features.
