import time
from PySide6.QtCore import QObject, Signal
from pynput import mouse


class MiddleMouseTrigger(QObject):
    triggered = Signal()

    def __init__(self, enabled=True, suppress=False):
        super().__init__()
        self._enabled, self._last = enabled, 0.0
        # NOTE: do NOT pass suppress=True to Listener — it blocks ALL mouse input.
        # Selective middle-click suppression needs win32_event_filter (phase 3).
        self.listener = mouse.Listener(on_click=self._on_click)

    def set_enabled(self, on):
        self._enabled = on

    def _on_click(self, x, y, button, pressed):
        if not self._enabled or not pressed or button != mouse.Button.middle:
            return
        now = time.monotonic()
        if now - self._last < 0.4:   # debounce
            return
        self._last = now
        self.triggered.emit()        # Qt queues this to the main thread — thread-safe

    def start(self):
        self.listener.start()

    def stop(self):
        self.listener.stop()
