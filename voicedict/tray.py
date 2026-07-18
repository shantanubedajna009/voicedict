from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from .widget import STATE_COLORS
from .icons import mic_icon

IDLE_ICON = "#cbd5e1"   # light, visible on dark taskbars, for idle/loading


class Tray(QSystemTrayIcon):
    def __init__(self, build_menu, on_toggle_widget):
        super().__init__(mic_icon(IDLE_ICON))
        self.setToolTip("VoiceDict — idle")
        m = QMenu()
        build_menu(m)
        self.setContextMenu(m)
        self.activated.connect(
            lambda reason: on_toggle_widget() if reason == QSystemTrayIcon.Trigger else None)

    def setState(self, st):
        color = IDLE_ICON if st in ("idle", "loading") else STATE_COLORS.get(st, IDLE_ICON)
        self.setToolTip(f"VoiceDict — {st}")
        self.setIcon(mic_icon(color))
