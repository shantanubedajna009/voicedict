import io

import keyring
import requests
import soundfile as sf


def _wav_bytes(audio, sr=16000):
    buf = io.BytesIO()
    sf.write(buf, audio, sr, format="WAV", subtype="PCM_16")
    buf.seek(0)
    return buf


class GroqSTT:
    """Cloud speech-to-text via Groq's Whisper endpoint (fast, generous free tier).

    Store your API key once (it is read from the OS keyring, not from config):
        python -c "import keyring; keyring.set_password('voicedict','groq','YOUR_KEY')"
    """

    URL = "https://api.groq.com/openai/v1/audio/transcriptions"

    def __init__(self, model="whisper-large-v3-turbo"):
        self.key = keyring.get_password("voicedict", "groq")
        self.model = model

    def transcribe(self, audio, vocab_hint: str = "") -> str:
        if audio is None or getattr(audio, "size", 0) == 0:
            return ""
        data = {"model": self.model, "language": "en",
                "response_format": "json", "temperature": "0"}
        if vocab_hint:
            data["prompt"] = vocab_hint   # biases spelling toward known vocabulary
        r = requests.post(
            self.URL,
            headers={"Authorization": f"Bearer {self.key}"},
            files={"file": ("audio.wav", _wav_bytes(audio), "audio/wav")},
            data=data,
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["text"].strip()
