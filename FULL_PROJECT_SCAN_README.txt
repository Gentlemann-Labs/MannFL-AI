MannFL AI — expanded read-only project scan (prototype)
Base GitHub main commit: 9c0ab7ba3701a520c7445fbbc2180d3752c32879

Changes-only package; not pushed to GitHub. Copy into local repository preserving folders and review before replacing newer work. Copy updated controller script into FL Studio's Settings\Hardware\MannFLAI folder and restart/reload FL Studio. Restart Python companion server. No VST3 rebuild is needed for this update because the existing plugin loads the dashboard from the Python server.

The scanner requests small MIDI pages. It attempts to enumerate up to 512 channels, 512 patterns, 128 mixer tracks including master, and 512 Playlist tracks. See per-section coverage for partial results. Data can be missing and names shortened; mixer Current utility track, effects beyond first 10 slots, plugin parameter values, and Playlist clip contents or positions are not included. Scan is not atomic and real FL API behavior is unverified. Keep the project stable during capture. Project scan and existing heartbeat are covered by simulated tests, not actual FL Studio.

Channel Rack generator plugin is only an option under consideration; this package does not change plugin type.
