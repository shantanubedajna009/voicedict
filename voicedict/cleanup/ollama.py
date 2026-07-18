import requests
from ..prompts import CLEANUP_SYSTEM_PROMPT, with_vocab_hint


class OllamaCleanup:
    """Local LLM cleanup via Ollama (https://ollama.com). Fully offline and free.

    Requires Ollama running with the model pulled, e.g. `ollama pull llama3.2`.
    Set the model/host in config.toml under [cleanup] if you use different ones.
    """

    def __init__(self, model="llama3.2", host="http://localhost:11434"):
        self.model, self.host = model, host

    def clean(self, text: str, vocab_hint: str = "") -> str:
        if not text.strip():
            return text
        r = requests.post(
            f"{self.host}/api/generate",
            json={"model": self.model, "system": CLEANUP_SYSTEM_PROMPT,
                  "prompt": with_vocab_hint(text, vocab_hint), "stream": False},
            timeout=120,
        )
        r.raise_for_status()
        return r.json()["response"].strip()
