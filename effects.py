"""Snowballs (roll, grab, throw, shatter), snowmen and the on/off button."""
import math, random
from PySide6.QtCore import Qt, QEvent, QPoint, QPointF, QRectF, QElapsedTimer, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication, QWidget

STEP, G, MAX_R = 5, 1500, 26
ROLL_MAX = 900      # faster pointer swipes crumble instead of rolling
BREAK = 850         # impact speed that shatters a ball


class Ball:
    def __init__(self, x, y, r=3.0):
        self.x, self.y, self.r = x, y, r
        self.vx = self.vy = self.angle = self.squash = self.age = 0.0
        self.key = self.base = self.left = None   # surface or ball it rests on


class Balls:
    def __init__(self, snow):
        self.s, self.all = snow, []
        self.roller = self.held = None
        self.idle, self.mouse = 0.0, (0, 0)

    def at(self, x, y):
        for b in reversed(self.all):
            if math.hypot(x - b.x, y - b.y) <= b.r + 3:
                return b

    def free(self, b):
        b.key = b.base = b.left = None

    def shatter(self, b):
        if b not in self.all:
            return
        self.all.remove(b)
        for _ in range(int(8 + b.r * 1.5)):
            a, v = random.uniform(0, 6.28), random.uniform(30, 260)
            self.s.clumps.append([b.x + math.cos(a) * b.r * .5, b.y + math.sin(a) * b.r * .5,
                                  math.cos(a) * v + b.vx * .2, math.sin(a) * v - 120,
                                  random.uniform(1, 1 + b.r / 6), random.uniform(.5, 1.2)])
        for other in [o for o in self.all if o.base is b]:
            self.free(other)

    def roll(self, mx, my, vx, down, dt):
        """Pushing the pointer along a snowy edge gathers a ball ahead of it."""
        edge = None
        for key, pile, left, top, segs in self.s.surfaces:
            if -35 < my - top < 12 and any(a <= mx <= c for a, c in segs):
                edge = key, pile, left, top
                break
        moving = 25 < abs(vx) < ROLL_MAX
        self.idle = 0.0 if moving else self.idle + dt
        b = self.roller
        if b and (b not in self.all or not edge or edge[0] != b.key
                  or down or abs(vx) >= ROLL_MAX or self.idle > .25):
            b.vx = max(-420, min(420, vx * .6))
            self.roller = None
            return
        if not edge or not moving or down:
            return
        key, pile, left, top = edge
        i, taken = int((mx - left) // STEP), 0.0
        for j in range(max(0, i - 2), min(len(pile), i + 3)):
            lost = pile[j] * min(1, dt * 14)
            pile[j] -= lost
            taken += lost
        if not b:
            if taken < .4 or len(self.all) >= 40:
                return
            b = self.roller = Ball(mx, top - 3)
            b.key, b.left = key, left
            self.all.append(b)
        b.r = min(MAX_R, math.sqrt(b.r * b.r + taken * STEP * .5))
        old = b.x
        b.x += (mx + math.copysign(b.r + 3, vx) - b.x) * min(1, dt * 18)
        b.y, b.vx, b.age = top - b.r, 0.0, 0.0
        b.angle += (b.x - old) / b.r

    def tick(self, mx, my, down, pressed, dt):
        px, py = self.mouse
        self.mouse = (mx, my)
        vx, vy = (mx - px) / max(dt, .001), (my - py) / max(dt, .001)
        if pressed and self.at(mx, my):
            self.held = self.at(mx, my)
            self.roller = None
            self.free(self.held)
        h = self.held
        if h and h in self.all:
            h.angle += (mx - h.x) / h.r
            h.x, h.y, h.age = mx, my, 0.0
            h.vx += (vx - h.vx) * min(1, dt * 20)
            h.vy += (vy - h.vy) * min(1, dt * 20)
            if not down:
                h.vx = max(-1800, min(1800, h.vx))
                h.vy = max(-1800, min(1800, h.vy))
                self.held = None
        else:
            self.held = None
            self.roll(mx, my, vx, down, dt)
        tops = {s[0]: s for s in self.s.surfaces}
        for b in list(self.all):
            if b not in self.all:
                continue
            b.squash *= max(0, 1 - dt * 9)
            if b is self.held or b is self.roller:
                continue
            if b.base:
                if b.base not in self.all:
                    self.free(b)
                else:
                    b.x += (b.base.x - b.x) * min(1, dt * 10)
                    b.y = b.base.y - (b.base.r + b.r) * .84
                continue
            if b.key is not None:
                s = tops.get(b.key)
                if not s or not any(a <= b.x <= c for a, c in s[4]):
                    self.free(b)
                else:
                    _, _pile, left, top, _ = s
                    old = b.x
                    b.x += b.vx * dt + (left - b.left)   # ride along with a dragged window
                    b.left, b.y = left, top - b.r
                    b.angle += (b.x - old - 0) / b.r
                    b.vx *= .35 ** dt
                    b.age += dt
                    if b.age > 45 and not any(o.base is b for o in self.all):
                        self.shatter(b)
                    continue
            self.fly(b, dt)

    def fly(self, b, dt):
        foot = b.y + b.r
        b.vy += G * dt
        b.x += b.vx * dt
        b.y += b.vy * dt
        b.angle += b.vx * dt / b.r
        speed = math.hypot(b.vx, b.vy)
        if not b.r <= b.x <= self.s.width() - b.r:
            if speed > BREAK:
                return self.shatter(b)
            b.x = max(b.r, min(self.s.width() - b.r, b.x))
            b.vx *= -.5
        for o in self.all:
            if o is b or o is self.held or math.hypot(b.x - o.x, b.y - o.y) > (b.r + o.r) * .9:
                continue
            if speed > BREAK * .7:       # a hard hit topples everything
                self.shatter(o)
                return self.shatter(b)
            if (b.y < o.y and b.vy > 0 and b.r <= o.r * 1.2
                    and abs(b.x - o.x) < o.r and not any(t.base is o for t in self.all)):
                b.base, b.vx, b.vy, b.squash = o, 0.0, 0.0, .2
                return
        for key, _pile, left, top, segs in self.s.surfaces:
            if b.vy > 0 and foot <= top + 1 and b.y + b.r >= top and any(a <= b.x <= c for a, c in segs):
                if speed > BREAK:
                    return self.shatter(b)
                if b.r < 5:
                    return self.shatter(b)
                b.squash, b.y = min(.3, b.vy / 1800), top - b.r
                if b.vy > 220:
                    b.vy *= -.28
                else:
                    b.vy, b.key, b.left = 0.0, key, left
                return
        if b.y > self.s.height() + 60:
            self.all.remove(b)

    def paint(self, p):
        for b in self.all:
            p.save()
            p.translate(b.x, b.y + b.r)
            p.scale(1 + b.squash, 1 - b.squash)
            p.translate(0, -b.r)
            g = QRadialGradient(-b.r * .35, -b.r * .4, b.r * 1.7)
            g.setColorAt(0, QColor(255, 255, 255))
            g.setColorAt(.6, QColor(238, 246, 255))
            g.setColorAt(1, QColor(185, 208, 236))
            p.setPen(QPen(QColor(140, 175, 215, 150), 1))
            p.setBrush(g)
            p.drawEllipse(QPointF(0, 0), b.r, b.r)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(170, 198, 230, 130))
            for k, d in ((0, .6), (2.2, .4), (4.1, .7)):   # speckles show the rotation
                p.drawEllipse(QPointF(math.cos(b.angle + k) * b.r * d,
                                      math.sin(b.angle + k) * b.r * d), b.r * .08, b.r * .08)
            p.restore()
        for b in self.all:
            n, o = 1, b
            while o.base and n < 6:
                n, o = n + 1, o.base
            if n >= 2 and not any(t.base is b for t in self.all):
                self.face(p, b, n)

    def face(self, p, b, n):
        r = b.r
        dx, dy = self.mouse[0] - b.x, self.mouse[1] - b.y
        d = math.hypot(dx, dy) or 1
        ex, ey = dx / d * r * .1, dy / d * r * .08    # eyes follow the pointer
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 45, 60))
        for side in (-.32, .32):
            p.drawEllipse(QPointF(b.x + side * r + ex, b.y - r * .2 + ey), r * .1, r * .1)
        p.setBrush(QColor(245, 135, 40))
        nose = QPainterPath(QPointF(b.x + ex, b.y - r * .02))
        nose.lineTo(b.x + ex + r * .75, b.y + r * .12)
        nose.lineTo(b.x + ex, b.y + r * .22)
        p.drawPath(nose)
        p.setBrush(QColor(215, 60, 70))
        p.drawRoundedRect(QRectF(b.x - r * .8, b.y + r * .62, r * 1.6, r * .35), r * .15, r * .15)
        if n >= 3:
            p.setBrush(QColor(45, 50, 70))
            p.drawRect(QRectF(b.x - r * .9, b.y - r * .95, r * 1.8, r * .22))
            p.drawRect(QRectF(b.x - r * .55, b.y - r * 1.75, r * 1.1, r * .85))
            m = b.base
            wave = math.sin(self.s.t * 3) * m.r * .15
            p.setPen(QPen(QColor(130, 90, 60), 2.2, Qt.SolidLine, Qt.RoundCap))
            for side in (-1, 1):
                p.drawLine(QPointF(m.x + side * m.r * .85, m.y),
                           QPointF(m.x + side * m.r * 1.8, m.y - m.r * .6 + side * wave))


class Toggle(QWidget):
    """Floating snowman with explicit click, hold, and drag interaction states."""

    IDLE, PRESSED, WAITING_CLICK, DRAGGING, LONG_PRESS, CONFIRMING, DOUBLE_CLICK = range(7)
    LONG_PRESS_MS = 1500

    def __init__(self, screen, action, on_double_click=None, on_long_press=None,
                 saved_position=None, position_changed=None):
        super().__init__()
        self.action = action
        self.on_double_click = on_double_click
        self.on_long_press = on_long_press
        self.position_changed = position_changed
        self.state = self.IDLE
        self._shutting_down = False
        self._press_global = QPoint()
        self._drag_offset = QPoint()
        self._progress = 0.0
        self._hold_clock = QElapsedTimer()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.resize(48, 52)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(
            "Click to toggle weather · double-click for preferences · "
            "hold 1.5 seconds to close · drag to move"
        )
        action.toggled.connect(lambda _checked: self.update())

        app = QApplication.instance()
        self.single_click = QTimer(self)
        self.single_click.setSingleShot(True)
        self.single_click.setInterval(app.styleHints().mouseDoubleClickInterval())
        self.single_click.timeout.connect(self._single_click_elapsed)
        self.hold_timer = QTimer(self)
        self.hold_timer.setSingleShot(True)
        self.hold_timer.setInterval(self.LONG_PRESS_MS)
        self.hold_timer.timeout.connect(self._long_press_elapsed)
        self.progress_timer = QTimer(self)
        self.progress_timer.setInterval(16)
        self.progress_timer.timeout.connect(self._refresh_hold_progress)

        self._restore_position(screen, saved_position)
        app.applicationStateChanged.connect(self._application_state_changed)
        self.show()

    def _restore_position(self, fallback_screen, saved_position):
        screen = fallback_screen or QApplication.primaryScreen()
        if not screen:
            self.move(24, 24)
            return
        area = screen.availableGeometry()
        if saved_position:
            name, x_ratio, y_ratio = saved_position
            matched = next((s for s in QApplication.screens() if s.name() == name), None)
            screen = matched or screen
            area = screen.availableGeometry()
            x = area.left() + round(max(0.0, min(1.0, x_ratio)) * max(0, area.width() - self.width()))
            y = area.top() + round(max(0.0, min(1.0, y_ratio)) * max(0, area.height() - self.height()))
            self.move(x, y)
        else:
            self.move(area.right() - self.width() - 14,
                      area.bottom() - self.height() - 14)
        self._clamp_to_screen()

    def _screen_for(self, top_left):
        center = top_left + QPoint(self.width() // 2, self.height() // 2)
        screen = QApplication.screenAt(center)
        if screen:
            return screen
        screens = QApplication.screens()
        if not screens:
            return QApplication.primaryScreen()
        return min(screens, key=lambda s: self._distance_to_rect(center, s.availableGeometry()))

    @staticmethod
    def _distance_to_rect(point, rect):
        dx = max(rect.left() - point.x(), 0, point.x() - rect.right())
        dy = max(rect.top() - point.y(), 0, point.y() - rect.bottom())
        return dx * dx + dy * dy

    def _clamp_to_screen(self, allow_gap=False):
        center = self.pos() + QPoint(self.width() // 2, self.height() // 2)
        screen = QApplication.screenAt(center)
        if screen is None and allow_gap:
            return
        screen = screen or self._screen_for(self.pos())
        if not screen:
            return
        area = screen.availableGeometry()
        x = min(max(self.x(), area.left()), max(area.left(), area.right() - self.width() + 1))
        y = min(max(self.y(), area.top()), max(area.top(), area.bottom() - self.height() + 1))
        self.move(x, y)

    def _save_position(self):
        self._clamp_to_screen()
        screen = self._screen_for(self.pos())
        if not screen or not self.position_changed:
            return
        area = screen.availableGeometry()
        x_span = max(1, area.width() - self.width())
        y_span = max(1, area.height() - self.height())
        self.position_changed((screen.name(),
                               max(0.0, min(1.0, (self.x() - area.left()) / x_span)),
                               max(0.0, min(1.0, (self.y() - area.top()) / y_span))))

    def restore_default_position(self):
        screen = QApplication.primaryScreen()
        if not screen:
            return
        area = screen.availableGeometry()
        self.move(area.right() - self.width() - 14,
                  area.bottom() - self.height() - 14)
        self._save_position()

    def _stop_press_timers(self):
        self.hold_timer.stop()
        self.progress_timer.stop()
        self._progress = 0.0
        self.update()

    def _single_click_elapsed(self):
        if self._shutting_down or self.state != self.WAITING_CLICK:
            return
        self.state = self.IDLE
        self.action.toggle()

    def _refresh_hold_progress(self):
        if self.state != self.PRESSED or not self._hold_clock.isValid():
            self.progress_timer.stop()
            return
        self._progress = min(1.0, self._hold_clock.elapsed() / self.LONG_PRESS_MS)
        self.update()

    def _long_press_elapsed(self):
        if self._shutting_down or self.state != self.PRESSED:
            return
        self.progress_timer.stop()
        self._progress = 1.0
        self.state = self.LONG_PRESS
        self.update()
        if self.on_long_press:
            self.on_long_press()
        else:
            self.confirmation_finished()

    def confirmation_finished(self):
        if self._shutting_down:
            return
        self.state = self.IDLE
        self._progress = 0.0
        self.update()

    def cancel_interaction(self, cancel_pending_click=True):
        self._stop_press_timers()
        if cancel_pending_click:
            self.single_click.stop()
        if not self._shutting_down:
            self.state = self.IDLE

    def shutdown(self):
        self._shutting_down = True
        self.cancel_interaction()
        self.hide()

    def _application_state_changed(self, state):
        if state != Qt.ApplicationActive:
            self.cancel_interaction()

    def event(self, e):
        if e.type() == QEvent.WindowDeactivate and self.state in (
                self.PRESSED, self.DRAGGING, self.WAITING_CLICK):
            self.cancel_interaction()
        return super().event(e)

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton or self._shutting_down:
            e.ignore()
            return
        if self.state == self.CONFIRMING:
            e.accept()
            return
        self._stop_press_timers()
        self.state = self.PRESSED
        self._press_global = e.globalPosition().toPoint()
        self._drag_offset = self._press_global - self.frameGeometry().topLeft()
        self._hold_clock.start()
        self.hold_timer.start()
        self.progress_timer.start()
        e.accept()

    def mouseMoveEvent(self, e):
        if self.state not in (self.PRESSED, self.DRAGGING) or not (e.buttons() & Qt.LeftButton):
            e.ignore()
            return
        global_pos = e.globalPosition().toPoint()
        if self.state == self.PRESSED:
            if (global_pos - self._press_global).manhattanLength() < QApplication.startDragDistance():
                e.accept()
                return
            self.state = self.DRAGGING
            self._stop_press_timers()
        self.move(global_pos - self._drag_offset)
        self._clamp_to_screen(allow_gap=True)
        e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            e.ignore()
            return
        if self.state == self.DRAGGING:
            self._stop_press_timers()
            self.state = self.IDLE
            self._save_position()
            e.accept()
            return
        if self.state == self.PRESSED:
            self._stop_press_timers()
            self.state = self.WAITING_CLICK
            self.single_click.start()
            e.accept()
            return
        if self.state in (self.LONG_PRESS, self.CONFIRMING, self.DOUBLE_CLICK):
            self._stop_press_timers()
            if self.state != self.CONFIRMING:
                self.state = self.IDLE
            e.accept()
            return
        e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() != Qt.LeftButton or self._shutting_down:
            e.ignore()
            return
        self.single_click.stop()
        self._stop_press_timers()
        self.state = self.DOUBLE_CLICK
        if self.on_double_click:
            self.on_double_click()
        else:
            self.action.toggle()
        e.accept()

    def paintEvent(self, _):
        on = self.action.isChecked()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 90, 150, 210) if on else QColor(90, 90, 100, 170))
        p.drawEllipse(3, 5, 42, 42)
        p.setBrush(QColor(255, 255, 255) if on else QColor(190, 190, 195))
        p.drawEllipse(QPointF(24, 33), 11, 11)
        p.drawEllipse(QPointF(24, 18), 8, 8)
        p.setBrush(QColor(40, 45, 60))
        for x in (21, 27):
            p.drawEllipse(QPointF(x, 16), 1.4, 1.4)
        p.setBrush(QColor(245, 135, 40))
        p.drawEllipse(QPointF(25, 20), 2.6, 1.3)
        if self._progress > 0:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(225, 243, 255, 95), 3.2))
            p.drawArc(QRectF(2.5, 2.5, 45, 45), 90 * 16, -360 * 16)
            p.setPen(QPen(QColor(171, 222, 255), 3.2, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(2.5, 2.5, 45, 45), 90 * 16,
                      -round(360 * 16 * self._progress))
