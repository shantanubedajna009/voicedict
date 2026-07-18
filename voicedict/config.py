from __future__ import annotations
import copy, os, tomllib, tomli_w
from pathlib import Path

# Where config, downloaded models, and logs live. Override with the VOICEDICT_HOME
# environment variable (e.g. to keep large models off your system drive); defaults to
# ~/.voicedict.
ROOT = Path(os.environ.get("VOICEDICT_HOME") or (Path.home() / ".voicedict"))
CONFIG_PATH = ROOT / "config.toml"
MODELS_DIR = ROOT / "models"
LOGS_DIR = ROOT / "logs"

# Friendly name -> AWS Bedrock model ID (used when [cleanup] provider = "bedrock").
# IDs vary by region; verify with: aws bedrock list-inference-profiles
CLEANUP_MODELS = {
    "Nova Lite":  "us.amazon.nova-lite-v1:0",
    "Nova Micro": "us.amazon.nova-micro-v1:0",
    "Haiku 4.5":  "us.anthropic.claude-haiku-4-5-20251001-v1:0",
}

DEFAULTS = {
    # device "auto" uses an NVIDIA GPU if available (see requirements-gpu.txt), else CPU.
    "stt": {"provider": "local",   # local | groq
            "local": {"model": "distil-large-v3", "device": "auto", "compute": "int8", "beam": 5}},
    # cleanup polishes the raw transcript (punctuation, fillers). none = paste raw.
    "cleanup": {"provider": "none", "model": "us.amazon.nova-lite-v1:0"},   # none | ollama | bedrock
    "aws": {"region": "us-east-1"},
    "trigger": {"middle_mouse": {"enabled": True, "suppress": False}},
    "audio": {"device": "default", "max_seconds": 120},
    "inject": {"auto_paste": True, "restore_clipboard": True},
    "feedback": {"sound": False},   # audio beeps on start/done/error
    # show = status pill (bottom-right); x/y=99999 sentinel -> auto-placed bottom-right on first run
    "widget": {"show": True, "x": 99999, "y": 99999},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load() -> dict:
    for d in (ROOT, MODELS_DIR, LOGS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        save(DEFAULTS)
        return copy.deepcopy(DEFAULTS)
    with open(CONFIG_PATH, "rb") as f:
        return _merge(DEFAULTS, tomllib.load(f))


def save(cfg: dict) -> None:
    with open(CONFIG_PATH, "wb") as f:
        tomli_w.dump(cfg, f)
