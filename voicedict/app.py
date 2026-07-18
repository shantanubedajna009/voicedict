import os, sys, threading, logging
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QAction
from . import config, vocab
from .audio import AudioRecorder
from .inject import Injector
from .trigger import MiddleMouseTrigger
from .widget import FloatingWidget
from .tray import Tray
from .pipeline import Pipeline
from .stt import get_stt
from .cleanup import get_cleanup
from . import feedback


def main():
    # Single instance: if VoiceDict is already running, exit quietly. Prevents a second
    # copy (e.g. auto-start + a manual launch) from double-handling the middle-click.
    import ctypes
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "VoiceDict_SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:   # ERROR_ALREADY_EXISTS
        return

    cfg = config.load()
    logging.basicConfig(filename=str(config.LOGS_DIR / "voicedict.log"),
                         level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)          # tray keeps running when widget hidden
    clipboard = app.clipboard()

    recorder = AudioRecorder(device=cfg["audio"]["device"], max_seconds=cfg["audio"]["max_seconds"])
    injector = Injector(clipboard, restore=cfg["inject"]["restore_clipboard"],
                         enabled=cfg["inject"]["auto_paste"])
    pipeline = Pipeline(recorder, cleanup_factory=lambda: get_cleanup(cfg), injector=injector)

    trigger = MiddleMouseTrigger(enabled=cfg["trigger"]["middle_mouse"]["enabled"],
                                  suppress=cfg["trigger"]["middle_mouse"]["suppress"])

    def build_menu(menu):
        cur = cfg["cleanup"]["model"]
        for name, mid in config.CLEANUP_MODELS.items():
            a = QAction(name, menu, checkable=True)
            a.setChecked(mid == cur)
            a.triggered.connect(lambda _=False, m=mid: (_set_model(m)))
            menu.addAction(a)
        menu.addSeparator()
        mm = QAction("Middle-mouse trigger", menu, checkable=True)
        mm.setChecked(cfg["trigger"]["middle_mouse"]["enabled"])
        mm.triggered.connect(lambda on: (_toggle_mm(on)))
        menu.addAction(mm)
        menu.addSeparator()
        v = QAction("Open my vocabulary…", menu)
        v.triggered.connect(_open_vocab)
        menu.addAction(v)
        menu.addSeparator()
        q = QAction("Quit VoiceDict", menu)
        q.triggered.connect(app.quit)
        menu.addAction(q)

    def _set_model(mid):
        cfg["cleanup"]["model"] = mid
        config.save(cfg)

    def _toggle_mm(on):
        cfg["trigger"]["middle_mouse"]["enabled"] = on
        config.save(cfg)
        trigger.set_enabled(on)

    def _open_vocab():
        # Plain text, one word per line: auto-learned words get a "\tcount" suffix;
        # a bare word you type yourself is pinned and always used as a hint.
        if not vocab.VOCAB_PATH.exists():
            vocab.VOCAB_PATH.parent.mkdir(parents=True, exist_ok=True)
            vocab.VOCAB_PATH.write_text("", encoding="utf-8")
        os.startfile(str(vocab.VOCAB_PATH))

    widget = FloatingWidget(cfg, build_menu)
    tray = Tray(build_menu, on_toggle_widget=lambda: widget.setVisible(not widget.isVisible()))

    pipeline.state_changed.connect(widget.setState)
    pipeline.state_changed.connect(tray.setState)
    if cfg.get("feedback", {}).get("sound", False):
        pipeline.state_changed.connect(feedback.on_state)   # audio cues (eyes-free), opt-in
    widget.clicked.connect(pipeline.toggle)
    trigger.triggered.connect(pipeline.toggle)
    trigger.start()
    if cfg["widget"].get("show", False):
        widget.show()
    tray.show()

    # Load Whisper once, off the UI thread; enable recording when ready.
    def _load():
        try:
            pipeline.set_ready(get_stt(cfg))
        except Exception:
            logging.exception("model load failed")

    threading.Thread(target=_load, daemon=True).start()

    sys.exit(app.exec())
