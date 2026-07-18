@echo off
REM Manually start VoiceDict (windowless, appears in the system tray).
REM If it's already running, the single-instance guard makes this a no-op.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m voicedict
