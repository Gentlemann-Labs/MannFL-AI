; Build from the repository root after building both artifacts:
;   ISCC.exe packaging\mannfl.iss
; This per-user installer does not install Python, a Gemini key, loopMIDI,
; or configure FL Studio MIDI ports. Never removes project/chat data.
#define MyAppName "MannFL AI"
#define MyAppVersion "0.5.0"

[Setup]
AppId={{1D8FD970-AD81-4B86-B1EC-695BAAC53248}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Gentlemann Labs
VersionInfoCompany=Gentlemann Labs
VersionInfoDescription=MannFL AI Installer
DefaultDirName={localappdata}\MannFLAI
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist-installer
OutputBaseFilename=MannFL-AI-Setup
SetupIconFile=mannfl.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
InfoBeforeFile=setup_info.txt
UninstallDisplayIcon={app}\Companion\MannFLAI-Bridge.exe
; Restart Manager may prompt the user to close applications using installed files.
; Never force-close FL or restart applications automatically.
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll,*.vst3
RestartApplications=no

[Tasks]
Name: "controller"; Description: "Install or replace the MannFL AI MIDI controller script in the default FL Studio user folder"; Flags: unchecked

[Files]
; Source paths are relative to the .iss file, not the terminal's cwd.
Source: "..\dist\MannFLAI-Bridge\*"; DestDir: "{app}\Companion"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\build-vst\MannFLAIPlugin_artefacts\Release\VST3\MannFL AI.vst3\*"; DestDir: "{commoncf64}\VST3\MannFL AI.vst3"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\integrations\fl-studio\MannFLAI\device_MannFLAI.py"; DestDir: "{userdocs}\Image-Line\FL Studio\Settings\Hardware\MannFLAI"; Flags: ignoreversion uninsneveruninstall; Tasks: controller

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssDone then
    MsgBox('MannFL AI is installed.' + #13#10 + #13#10 +
      'If FL Studio does not find the plugin, add this path in Plugin Manager and rescan:' + #13#10 +
      ExpandConstant('{commoncf64}\VST3') + #13#10 + #13#10 +
      'Project metadata also requires the MIDI controller and your existing virtual MIDI port setup. A Gemini API key is still required for cloud AI.', mbInformation, MB_OK);
end;
