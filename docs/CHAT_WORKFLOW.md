# Song chats and screenshots (prototype)

Start the companion bridge and open MannFL AI in FL Studio. Create a song chat using New chat; the selected chat keeps its text and attachment labels locally in %LOCALAPPDATA%\MannFLAI\chats.json. Chats are separate, but older sessions from previous app versions were temporary and are not imported. The model receives up to the latest 12 text messages. Audio and screenshots from old messages are not retained or sent again.

Use Capture project to save a read-only reference snapshot, then click a project card to view and select it. The selected reference is sent with your next messages until deselected. A project snapshot has limited coverage: consult the coverage fields, and do not assume Playlist clip positions or plugin settings are included.

Choose the Windows output used by FL Studio under Audio output & information. Click the round record icon to arm or stop capture. While FL playback is reported, the companion buffers up to 30 seconds of the selected Windows output. If audio is buffered, it is included each time you send a chat message until cleared with the × icon. It may include other applications. This is the combined output, not separate tracks. Audio does not leave the computer until Send is pressed.

Copy a screenshot using your normal Windows screenshot tool, click the message box and paste it with Ctrl+V. A small image attachment appears; remove it if needed. Write a question and press Send. The image is sent to Gemini only on Send, and is not saved in chat history. It shows only what appears in the screenshot, not the complete arrangement or plugin state. This paste workflow still requires validation in FL Studio WebView2 on Windows.

Use a Gemini model and API account supporting image and audio input. This prototype was checked with local simulations and mocked providers; the Windows FL Studio window capture, live MIDI, output loopback, plugin window and Gemini response must be tested on the target machine.
