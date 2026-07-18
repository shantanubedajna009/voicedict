import logging
import os

# Must be set before huggingface_hub is imported (via faster_whisper below).
# On Windows, hf_xet (the accelerated downloader) can fail during its own log-init
# with "os error 183", taking the whole model download down with it — disable it so
# the plain HTTP downloader is used. Also silence the symlink-caching warning, which
# fires when Windows Developer Mode is off (HF Hub falls back to file copies — harmless).
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def _register_cuda_dlls():
    # Make the pip-installed CUDA runtime libs (nvidia-cublas-cu12, nvidia-cudnn-cu12)
    # discoverable so CTranslate2 can load them for GPU inference. Without this, GPU
    # transcription dies with "cublas64_12.dll not found". Must run BEFORE faster_whisper
    # (-> ctranslate2) is imported. Harmless if the packages aren't installed (CPU still works).
    try:
        import ctypes
        import nvidia
        from pathlib import Path
        for base in nvidia.__path__:            # every nvidia-*-cu12 package
            for pkg in Path(base).iterdir():    # cublas, cudnn, cuda_runtime, cuda_nvrtc, ...
                for libdir in ("bin", "lib"):
                    d = pkg / libdir
                    if d.is_dir():
                        os.add_dll_directory(str(d))
        # add_dll_directory makes these findable for ctypes, but CTranslate2 loads
        # cublas at model-creation via its own LoadLibrary that ignores that list.
        # Pre-loading them into the process (dependency order first) means ct2's
        # load finds them already resident. Version-pinned names for CUDA 12 / cuDNN 9.
        for dll in ("cudart64_12.dll", "cublasLt64_12.dll", "cublas64_12.dll", "cudnn64_9.dll"):
            try:
                ctypes.WinDLL(dll)
            except Exception:
                logging.debug("CUDA preload failed: %s", dll, exc_info=True)
    except Exception:
        logging.debug("CUDA DLL registration skipped", exc_info=True)


_register_cuda_dlls()

import numpy as np
from faster_whisper import WhisperModel
from ..config import MODELS_DIR


class LocalSTT:
    def __init__(self, model="distil-small.en", device="cpu", compute="int8", beam=1):
        self._name, self._device, self._compute, self._beam = model, device, compute, beam
        # Try purely-local first: once cached, loading never touches the network.
        # Only fall back to a network-enabled load on a genuine first run.
        try:
            self.model = self._load(device, compute, local_files_only=True)
            return
        except Exception:
            logging.info("Model not cached locally yet; downloading (first run only)")
        try:
            self.model = self._load(device, compute, local_files_only=False)
        except Exception:
            logging.exception("Device load failed; falling back to CPU int8")
            self.model = self._load("cpu", "int8", local_files_only=False)
            self._device, self._compute = "cpu", "int8"

    def _load(self, device, compute, local_files_only):
        return WhisperModel(self._name, device=device, compute_type=compute,
                            download_root=str(MODELS_DIR), local_files_only=local_files_only)

    def transcribe(self, audio: np.ndarray, vocab_hint: str = "") -> str:
        if audio.size == 0:
            return ""
        try:
            return self._run(audio, vocab_hint)
        except RuntimeError as e:
            msg = str(e).lower()
            if self._device != "cpu" and any(k in msg for k in ("cublas", "cuda", "cudnn")):
                # GPU loaded fine but the CUDA runtime libs aren't usable — this only
                # surfaces when the encoder actually runs (not at load time, and not on
                # silence that the VAD strips first). Rebuild on CPU once and retry so a
                # single dictation still succeeds instead of throwing.
                logging.warning("CUDA/cuBLAS unavailable at inference; switching to CPU int8")
                self.model = self._load("cpu", "int8", local_files_only=True)
                self._device, self._compute = "cpu", "int8"
                return self._run(audio, vocab_hint)
            raise

    def _run(self, audio: np.ndarray, vocab_hint: str = "") -> str:
        segments, _ = self.model.transcribe(
            audio, language="en", vad_filter=True, beam_size=self._beam,
            condition_on_previous_text=False,   # fewer hallucination loops on short clips
            hotwords=vocab_hint or None,   # bias decoding toward the user's known vocabulary
        )
        return " ".join(s.text.strip() for s in segments).strip()
