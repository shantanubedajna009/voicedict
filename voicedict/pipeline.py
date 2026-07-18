import logging
from enum import Enum
from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool, QTimer
from . import vocab


class State(str, Enum):
    LOADING = "loading"
    IDLE = "idle"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    CLEANING = "cleaning"
    DONE = "done"
    ERROR = "error"


class _Signals(QObject):
    done = Signal(str)
    failed = Signal(str)
    stage = Signal(str)


class _Worker(QRunnable):
    def __init__(self, stt, cleanup, audio):
        super().__init__()
        self.stt, self.cleanup, self.audio = stt, cleanup, audio
        self.signals = _Signals()

    def run(self):
        try:
            hint = vocab.hint()   # small, frequency-ranked vocabulary; biases both stages
            raw = self.stt.transcribe(self.audio, vocab_hint=hint)
            if not raw.strip():
                self.signals.done.emit("")
                return
            self.signals.stage.emit("cleaning")   # STT done → now LLM cleanup
            try:
                text = self.cleanup.clean(raw, vocab_hint=hint)
            except Exception:
                logging.exception("cleanup failed; pasting raw")
                text = raw
            try:
                vocab.record(text)   # passively learn recurring proper nouns/jargon
            except Exception:
                logging.debug("vocab record failed", exc_info=True)
            self.signals.done.emit(text)
        except Exception as e:
            logging.exception("stt failed")
            self.signals.failed.emit(str(e))


class Pipeline(QObject):
    state_changed = Signal(str)

    def __init__(self, recorder, cleanup_factory, injector):
        super().__init__()
        self.recorder, self.cleanup_factory, self.injector = recorder, cleanup_factory, injector
        self.stt = None            # assigned after model loads
        self.state = State.LOADING
        self.pool = QThreadPool.globalInstance()

    def set_ready(self, stt):
        self.stt = stt
        self._set(State.IDLE)

    def _set(self, s):
        self.state = s
        self.state_changed.emit(s.value)

    def toggle(self):
        if self.stt is None or self.state in (State.TRANSCRIBING, State.CLEANING):
            return
        if self.state == State.IDLE:
            self.recorder.start()
            self._set(State.RECORDING)
        elif self.state == State.RECORDING:
            audio = self.recorder.stop()
            self._set(State.TRANSCRIBING)
            w = _Worker(self.stt, self.cleanup_factory(), audio)   # cleanup rebuilt → live model switch
            w.signals.done.connect(self._on_done)
            w.signals.failed.connect(self._on_failed)
            w.signals.stage.connect(self._on_stage)
            self.pool.start(w)

    def _on_stage(self, name):
        if name == "cleaning":
            self._set(State.CLEANING)

    def _on_done(self, text):
        if text:
            self.injector.paste(text)     # main thread (queued signal)
        self._set(State.DONE)
        QTimer.singleShot(800, lambda: self._set(State.IDLE))

    def _on_failed(self, msg):
        self._set(State.ERROR)
        QTimer.singleShot(1500, lambda: self._set(State.IDLE))
