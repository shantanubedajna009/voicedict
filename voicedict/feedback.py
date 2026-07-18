import logging
import threading

try:
    import winsound
except ImportError:   # non-Windows safety; app targets Windows
    winsound = None


def _safe_beep(freq, dur):
    try:
        winsound.Beep(freq, dur)
    except Exception:
        logging.debug("beep failed", exc_info=True)


def _beep(freq, dur):
    # winsound.Beep is blocking — run it off the UI thread so state changes stay snappy.
    if winsound is None:
        return
    threading.Thread(target=_safe_beep, args=(freq, dur), daemon=True).start()


def on_state(state):
    # Eyes-free audio cues for the mouse-only / no-widget flow on a TV.
    if state == "recording":
        _beep(880, 100)     # mid tone  -> listening
    elif state == "done":
        _beep(1320, 110)    # high tone -> text pasted
    elif state == "error":
        _beep(400, 260)     # low tone  -> something failed
