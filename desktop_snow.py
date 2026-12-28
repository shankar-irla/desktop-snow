"""Desktop Snow: calm snowfall that settles on windows and crumbles at your touch."""
import math, random, sys

from PySide6.QtCore import Qt, QTimer, QPointF, QElapsedTimer
from PySide6.QtGui import (QColor, QCursor, QIcon, QPainter, QPainterPath, QPen,
                           QPixmap, QRadialGradient)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

import system
from effects import Balls, Toggle

STEP, MAX_PILE, FLAKES = 5, 13, 130


def sprite(size, alpha):
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QRadialGradient(size, size, size)
    g.setColorAt(0, QColor(255, 255, 255, alpha))
    g.setColorAt(.6, QColor(225, 238, 255, alpha))
    g.setColorAt(1, QColor(150, 185, 225, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(0, 0, size * 2, size * 2)
    p.end()
    return pm


def subtract(segments, a, b):
    out = []
    for s, e in segments:
        if b <= s or a >= e:
            out.append((s, e))
            continue
        if s < a:
            out.append((s, a))
        if b < e:
            out.append((b, e))
    return out


class Snow(QWidget):
    def __init__(self, screen, sprites):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setGeometry(screen.geometry())
        area = screen.availableGeometry()
        self.roof = area.top() - screen.geometry().top()
        self.ground = area.bottom() - screen.geometry().top() + 1
        self.sprites, self.piles, self.surfaces = sprites, {}, []
        self.clumps, self.slides, self.fullscreen = [], {}, False
        self.t, self.mouse, self.wind_x, self.was_down = 0.0, None, 0.0, False
        self.flakes = [self.flake(random.uniform(0, self.height())) for _ in range(FLAKES)]
        self.balls = Balls(self)
        self.show()
        system.keep_on_top(self)
        system.click_through(self, True)

    def flake(self, y=-10):
        i = random.choices(range(len(self.sprites)), weights=(8, 6, 4, 2))[0]
        return [random.uniform(0, self.width()), y, 22 + i * 13 + random.random() * 10,
                random.uniform(0, 6.28), i, 0.0]

    def pile(self, key, width):
        n = max(3, int(width // STEP) + 1)
        if len(self.piles.get(key, ())) != n:
            self.piles[key] = [0.0] * n
        return self.piles[key]

    def scan(self):
        wins = system.list_windows(self)
        fg = system.foreground()
        self.fullscreen = any(h == fg and l <= 0 and t <= 0 and r >= self.width()
                              and b >= self.height() for h, (l, t, r, b) in wins)
        self.surfaces, above = [], []
        for h, (l, t, r, b) in wins:
            segs = [(max(l, 0), min(r, self.width()))]
            for al, at, ar, ab in above:
                if at <= t <= ab:
                    segs = subtract(segs, al, ar)
            above.append((l, t, r, b))
            if self.roof + MAX_PILE < t < self.ground and segs and segs[0][0] < segs[0][1]:
                self.surfaces.append((h, self.pile(h, r - l), l, t, segs))
        floor = self.pile("floor", self.width())
        self.surfaces.append(("floor", floor, 0, self.ground, [(0, self.width())]))

    def under(self, x, y):
        """The pile under the pointer, as (key, column)."""
        for key, pile, left, top, segs in self.surfaces:
            i = int((x - left) // STEP)
            if (0 <= i < len(pile) and pile[i] > 1.5 and top - pile[i] - 7 <= y <= top + 2
                    and any(a <= x <= b for a, b in segs)):
                return key, i

    def tick(self, dt):
        self.t += dt
        pos = self.mapFromGlobal(QCursor.pos())
        mx, my = pos.x(), pos.y()
        vx = (mx - self.mouse[0]) / dt if self.mouse and dt else 0.0
        self.mouse = (mx, my)
        self.wind_x += (max(-900, min(900, vx)) - self.wind_x) * min(1, dt * 8)  # eased

        down = system.buttons()[0]
        pressed = down and not self.was_down
        ball = None if self.fullscreen else self.balls.at(mx, my)
        if not self.fullscreen:
            self.balls.tick(mx, my, down, pressed, dt)
        hit = None if self.fullscreen or ball or self.balls.held else self.under(mx, my)
        if hit and (pressed or abs(vx) >= 900):  # click or fast swipe collapses
            key, i = hit
            reach = 40 if down and not self.was_down else 14
            old = self.slides.get(key)
            if not old or abs(old[0] - i) > 6 or reach > old[2]:
                self.slides[key] = [i, 0.0, reach]
        self.was_down = down
        grab = bool(hit or ball or self.balls.held)
        system.click_through(self, not grab)
        if grab:
            self.setCursor(Qt.ClosedHandCursor if down else Qt.OpenHandCursor)

        tops = {s[0]: s for s in self.surfaces}
        for key, slide in list(self.slides.items()):
            centre, front, reach = slide
            slide[1] = front = front + 60 * dt
            if key not in tops or front > reach + 12:
                del self.slides[key]
                continue
            _, pile, left, top, _segs = tops[key]
            for i in range(max(0, int(centre - min(front, reach))),
                           min(len(pile), int(centre + min(front, reach)) + 1)):
                lost = pile[i] * min(1, dt * 9)
                pile[i] -= lost
                if lost > .25 and random.random() < .35:
                    self.clumps.append([left + i * STEP, top - pile[i],
                                        self.wind_x * .12 + random.uniform(-25, 25),
                                        random.uniform(-50, 10), 1.2 + lost * 1.6, 1.3])

        for c in self.clumps:
            c[3] += 700 * dt
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[5] -= dt
        self.clumps = [c for c in self.clumps if c[5] > 0 and c[1] < self.height()][-600:]

        breeze = math.sin(self.t * .13) * 14 + math.sin(self.t * .41) * 7
        for n, f in enumerate(self.flakes):
            dx, dy = f[0] - mx, f[1] - my
            near = max(0.0, 1 - math.hypot(dx, dy) / 90)
            f[5] += (math.copysign(120, dx) + self.wind_x * .5) * near * dt * 4
            f[5] *= .96 ** (dt * 60)
            old = f[1]
            f[1] += f[2] * dt
            f[0] = (f[0] + (math.sin(self.t * .9 + f[3]) * 11 + breeze + f[5]) * dt) % self.width()
            if self.land(f[0], old, f[1]) or f[1] > self.ground:
                self.flakes[n] = self.flake()

        for pile in self.piles.values():  # settle into soft mounds
            k = min(.25, dt * 2)
            prev = pile[0]
            for i in range(1, len(pile) - 1):
                here = pile[i]
                pile[i] = max(0.0, here + ((prev + pile[i + 1]) / 2 - here) * k - .02 * dt)
                prev = here
        self.update()

    def land(self, x, old_y, new_y):
        for _key, pile, left, top, segs in self.surfaces:
            if any(a <= x <= b for a, b in segs):
                i = min(max(int((x - left) // STEP), 0), len(pile) - 1)
                if old_y <= top - pile[i] <= new_y:
                    for d in range(-3, 4):
                        if 0 < i + d < len(pile) - 1:
                            pile[i + d] = min(MAX_PILE, pile[i + d] + 1.3 * math.exp(-d * d / 3))
                    return True
        return False

    def paintEvent(self, _):
        if self.fullscreen:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(140, 175, 215, 140), 1))
        p.setBrush(QColor(248, 251, 255, 245))
        for _key, pile, left, top, segs in self.surfaces:
            for a, b in segs:
                first = max(int((a - left) // STEP), 0)
                last = min(int((b - left) // STEP), len(pile) - 1)
                if last - first < 2:
                    continue
                path = QPainterPath(QPointF(left + first * STEP, top))
                for i in range(first, last):  # curves through midpoints
                    path.quadTo(left + i * STEP, top - pile[i],
                                left + (i + .5) * STEP, top - (pile[i] + pile[i + 1]) / 2)
                path.lineTo(left + last * STEP, top)
                p.drawPath(path)
        p.setPen(Qt.NoPen)
        for x, y, _vx, _vy, r, life in self.clumps:
            p.setBrush(QColor(240, 247, 255, int(255 * min(1, life))))
            p.drawEllipse(QPointF(x, y), r, r)
        self.balls.paint(p)
        for x, y, _s, _ph, i, _vx in self.flakes:
            pm = self.sprites[i]
            p.drawPixmap(QPointF(x - pm.width() / 2, y - pm.height() / 2), pm)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    sprites = [sprite(*v) for v in ((2, 180), (3, 215), (4, 240), (6, 200))]
    layers = [Snow(s, sprites) for s in app.screens()]

    tray = QSystemTrayIcon(QIcon(sprite(16, 255)), app)
    menu = QMenu()
    on = menu.addAction("Snow")
    on.setCheckable(True)
    on.setChecked(True)

    def switch(v):
        for w in layers:
            w.setVisible(v)
            if not v:  # completely off: forget all snow and balls
                w.piles.clear()
                w.clumps.clear()
                w.slides.clear()
                w.balls = Balls(w)
                w.scan()
            else:
                system.keep_on_top(w)
        system.keep_on_top(button)

    on.toggled.connect(switch)
    menu.addAction("Quit").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.show()
    button = Toggle(app.primaryScreen(), on)

    clock = QElapsedTimer()
    clock.start()

    def frame():
        dt = min(clock.nsecsElapsed() / 1e9, .05)
        clock.restart()
        for w in layers:
            if w.isVisible():
                w.tick(dt)

    def rescan():
        for w in layers:
            w.scan()
            if w.isVisible():
                system.keep_on_top(w)
        button.setVisible(not any(w.fullscreen and w.isVisible() for w in layers))
        system.keep_on_top(button)

    rescan()
    timers = []
    for fn, ms in ((frame, 16), (rescan, 100)):
        timer = QTimer()
        timer.setTimerType(Qt.PreciseTimer)
        timer.timeout.connect(fn)
        timer.start(ms)
        timers.append(timer)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
