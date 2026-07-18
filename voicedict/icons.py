from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPixmap, QPainter, QColor, QBrush, QPen, QIcon


def mic_pixmap(color, size=64) -> QPixmap:
    """A clean microphone glyph in `color` on a transparent background."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    s = size

    # mic body (vertical capsule)
    body_w, body_h = s * 0.30, s * 0.46
    bx, by = (s - body_w) / 2, s * 0.10
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(c))
    p.drawRoundedRect(QRectF(bx, by, body_w, body_h), body_w / 2, body_w / 2)

    # holder arc (cradles the body from below) + stand + base
    pen = QPen(c, s * 0.055)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    m = s * 0.20
    p.drawArc(QRectF(m, s * 0.30, s - 2 * m, s * 0.42), 180 * 16, 180 * 16)
    p.drawLine(QPointF(s / 2, s * 0.72), QPointF(s / 2, s * 0.86))
    p.drawLine(QPointF(s * 0.34, s * 0.88), QPointF(s * 0.66, s * 0.88))
    p.end()
    return pm


def mic_icon(color, size=64) -> QIcon:
    return QIcon(mic_pixmap(color, size))
