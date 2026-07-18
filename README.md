# VoiceDict

Mouse-only, system-wide voice dictation for Windows. Press your **middle mouse button**,
speak, press it again — your words are transcribed locally with Whisper, optionally polished
by an LLM, and pasted into whatever text field you're in. No keyboard required.

Built for situations where a keyboard is awkward — e.g. a laptop connected to a TV, driven
by a mouse.

## Features

- **Local speech-to-text** with [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
  (`distil-large-v3` by default) — private, offline, free. Uses your NVIDIA GPU if available
  (~0.5 s per phrase), falls back to CPU automatically.
- **Mouse-only trigger** — middle-click to start/stop. No keyboard shortcuts needed.
- **Auto-paste** into the focused field, without stealing keyboard focus.
- **Status pill** (translucent, corner of the screen) + **tray icon** show the state:
  recording → transcribing → cleaning up → pasted.
- **Optional LLM cleanup** to fix punctuation, capitalization and remove filler words —
  local via [Ollama](https://ollama.com), or cloud via AWS Bedrock. Off by default.
- **Optional cloud STT** via [Groq](https://groq.com) if you'd rather not run a model locally.

## Requirements

- Windows 10/11 (uses Win32 APIs for focus-safe pasting and the always-on-top pill).
- Python 3.11+.
- Optional: an NVIDIA GPU for fast transcription.

## Install

```powershell
git clone https://github.com/<you>/voicedict.git
cd voicedict
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Optional, for NVIDIA GPU acceleration:
pip install -r requirements-gpu.txt
```

## Run

```powershell
python -m voicedict
```

A microphone icon appears in the system tray and a small status pill in the corner. The
first run downloads the Whisper model (~1.4 GB) into your data folder.

- **Middle-click** anywhere → starts recording (pill turns red).
- Speak, then **middle-click again** → it transcribes and pastes into the focused field.
- **Right-click** the tray icon or pill for the menu (switch cleanup model, quit).

To start it automatically at login, drop a shortcut to `python -m voicedict` (via
`pythonw.exe`, so there's no console window) into your Startup folder (`shell:startup`).

## Configuration

Config lives at `~/.voicedict/config.toml` (or set the `VOICEDICT_HOME` environment
variable to keep the models/config/logs elsewhere — handy to keep large models off your
system drive). See [`config.example.toml`](config.example.toml) for all options.

Common tweaks:

| Setting | Options |
|---|---|
| `[stt.local] model` | `distil-large-v3` (accurate) · `distil-small.en` · `base.en` (faster) |
| `[stt.local] device` | `auto` · `cuda` · `cpu` |
| `[cleanup] provider` | `none` (paste raw) · `ollama` (local) · `bedrock` (AWS) |

### Optional: LLM cleanup

Cleanup turns rambly speech into clean text (fixes punctuation, strips "um/uh"). It never
sees your audio — only the transcript — so it can't recover a misheard word; use a bigger
STT model for accuracy, and cleanup for polish.

- **Ollama (local, free):** install [Ollama](https://ollama.com), `ollama pull llama3.2`,
  then set `[cleanup] provider = "ollama"`.
- **AWS Bedrock (cloud):** configure AWS credentials, enable model access in the Bedrock
  console, set `[cleanup] provider = "bedrock"`. If cleanup fails for any reason, VoiceDict
  falls back to pasting the raw transcript.

### Optional: cloud STT (Groq)

Instead of local Whisper, use Groq's hosted Whisper: get a free API key, store it with
`python -c "import keyring; keyring.set_password('voicedict','groq','YOUR_KEY')"`, then set
`[stt] provider = "groq"`.

## How it works

```
middle-click ─► record mic ─► Whisper (local/GPU) ─► optional LLM cleanup ─► paste
```

The status pill and tray reflect each stage. Recording, transcription and cleanup run off
the UI thread so the app stays responsive.

## License

MIT — see [LICENSE](LICENSE).
