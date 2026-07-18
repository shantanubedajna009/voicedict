import ctypes
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QBrush, QFont, QPainterPath, QGuiApplication
from PySide6.QtWidgets import QWidget, QMenu
from . import config

# state -> (dot color, label). Idle shows just a faint dot (no label) so it's unobtrusive.
STATES = {
    "loading":      ("#9ca3af", "Loading model…"),
    "idle":         ("#6b7280", ""),
    "recording":    ("#ef4444", "Recording"),
    "transcribing": ("#f59e0b", "Transcribing…"),
    "cleaning":     ("#3b82f6", "Cleaning up…"),
    "done":         ("#22c55e", "Pasted"),
    "error":        ("#b91c1c", "Error"),
}
STATE_COLORS = {k: v[0] for k, v in STATES.items()}   # tray reuses this

PILL_W, PILL_H = 152, 30


class FloatingWidget(QWidget):
    clicked = Signal()

    def __init__(self, cfg, build_menu):
        super().__init__()
        self.cfg, self.build_menu = cfg, build_menu
        self._state, self._press, self._drag, self._off = "loading", None, False, None
        self.setFixedSize(PILL_W, PILL_H)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._place_on_screen()

    def showEvent(self, e):
        super().showEvent(e)
        self._no_activate()

    def _no_activate(self):
        # WS_EX_NOACTIVATE: interacting with the pill must NOT steal focus from the target field.
        GWL_EXSTYLE, WS_EX_NOACTIVATE = -20, 0x08000000
        u = ctypes.windll.user32
        get = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
        set_ = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
        hwnd = int(self.winId())
        set_(hwnd, GWL_EXSTYLE, get(hwnd, GWL_EXSTYLE) | WS_EX_NOACTIVATE)

    def _place_on_screen(self):
        # Default sentinel (99999) or any off-screen saved pos -> snap to bottom-right corner.
        x, y = self.cfg["widget"]["x"], self.cfg["widget"]["y"]
        geo = QGuiApplication.primaryScreen().availableGeometry()
        min_x, min_y = geo.x(), geo.y()
        max_x, max_y = geo.x() + geo.width() - PILL_W, geo.y() + geo.height() - PILL_H
        if not (min_x <= x <= max_x and min_y <= y <= max_y):
            x, y = max_x - 16, max_y - 16
            self.cfg["widget"]["x"], self.cfg["widget"]["y"] = x, y
            config.save(self.cfg)
        self.move(x, y)

    def setState(self, st):
        self._state = st
        self.setWindowOpacity(0.40 if st == "idle" else 0.94)   # faint when idle
        self.update()

    def paintEvent(self, e):
        color, label = STATES.get(self._state, STATES["idle"])
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, PILL_W, PILL_H), PILL_H / 2, PILL_H / 2)
        p.fillPath(path, QColor(24, 24, 27, 225))          # dark translucent pill
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(color)))
        p.drawEllipse(10, PILL_H / 2 - 5, 10, 10)           # status dot
        if label:
            p.setPen(QColor("#e5e7eb"))
            f = QFont()
            f.setPointSize(9)
            p.setFont(f)
            p.drawText(QRectF(28, 0, PILL_W - 34, PILL_H), Qt.AlignVCenter | Qt.AlignLeft, label)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.globalPosition().toPoint()
            self._drag = False
            self._off = self._press - self.frameGeometry().topLeft()
        elif e.button() == Qt.RightButton:
            m = QMenu()
            self.build_menu(m)
            m.exec(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self._press is None or not (e.buttons() & Qt.LeftButton):
            return
        gp = e.globalPosition().toPoint()
        if (gp - self._press).manhattanLength() > 6:
            self._drag = True
        if self._drag:
            self.move(gp - self._off)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self._press is None:
            return
        if self._drag:
            self.cfg["widget"]["x"], self.cfg["widget"]["y"] = self.x(), self.y()
            config.save(self.cfg)
        elif self._state in ("idle", "recording"):
            self.clicked.emit()          # left-click the pill also toggles (bonus trigger)
        self._press = None
