import threading
import numpy as np
import sounddevice as sd


class AudioRecorder:
    """Records mono 16 kHz and returns float32 in [-1, 1] (what faster-whisper wants)."""

    def __init__(self, device="default", samplerate=16000, max_seconds=120):
        self.sr = samplerate
        self.device = None if device in (None, "default") else device
        self.max_frames = samplerate * max_seconds
        self._frames, self._stream, self._lock = [], None, threading.Lock()

    def _cb(self, indata, frames, time_info, status):
        with self._lock:
            self._frames.append(indata.copy())

    def start(self):
        self._frames = []
        self._stream = sd.InputStream(samplerate=self.sr, channels=1, dtype="int16",
                                       device=self.device, callback=self._cb)
        self._stream.start()

    def stop(self) -> np.ndarray:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        with self._lock:
            if not self._frames:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(self._frames, axis=0).flatten()
        return (audio.astype(np.float32) / 32768.0)


def list_input_devices():
    return [(i, d["name"]) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
