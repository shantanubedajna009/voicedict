import time
from pynput.keyboard import Controller, Key
from PySide6.QtCore import QTimer


class Injector:
    """Set clipboard, synthesize Ctrl+V into whatever window currently has focus."""

    def __init__(self, clipboard, restore=True, enabled=True):
        self.clipboard, self.restore, self.enabled = clipboard, restore, enabled
        self.kbd = Controller()

    def paste(self, text: str):
        if not text:
            return
        old = self.clipboard.text() if self.restore else None
        self.clipboard.setText(text)
        time.sleep(0.05)  # let the clipboard settle before pasting
        if self.enabled:
            with self.kbd.pressed(Key.ctrl):
                self.kbd.press("v")
                self.kbd.release("v")
        if self.restore and old is not None:
            QTimer.singleShot(400, lambda: self.clipboard.setText(old))
