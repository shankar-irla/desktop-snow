"""Desktop Snow: a quiet, interactive weather layer for your desktop."""
import math
import random
import sys

from PySide6.QtCore import Qt, QTimer, QPointF, QElapsedTimer, QSettings
from PySide6.QtGui import (
    QAction, QActionGroup, QColor, QCursor, QIcon, QPainter, QPainterPath, QPen,
    QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget

import system
from effects import Balls, Toggle
from preferences import PreferencesDialog, WEATHER

STEP, MAX_PILE, FLAKE_CAP = 5, 13, 240
DEFAULTS = {
    "mode": "Snow", "mix": "", "intensity": 1.0, "wind": 0,
    "opacity": 100, "interaction": True, "melt": False,
    "pause_fullscreen": True, "hide_capture": True,
}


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


def load_preferences():
    stored = QSettings("Irla Studio", "Desktop Snow")
    result = dict(DEFAULTS)
    for key, default in DEFAULTS.items():
        value = stored.value(key, default)
        try:
            if isinstance(default, bool):
                result[key] = str(value).lower() in ("1", "true", "yes", "on")
            elif isinstance(default, float):
                result[key] = float(value)
            elif isinstance(default, int):
                result[key] = int(value)
            else:
                result[key] = str(value)
        except (TypeError, ValueError):
            result[key] = default
    if result["mode"] not in WEATHER:
        result["mode"] = DEFAULTS["mode"]
    if result["mix"] not in WEATHER or result["mix"] == result["mode"]:
        result["mix"] = ""
    result["intensity"] = max(.25, min(1.8, result["intensity"]))
    result["wind"] = max(-100, min(100, result["wind"]))
    result["opacity"] = max(20, min(100, result["opacity"]))
    return result


def load_snowman_position():
    stored = QSettings("Irla Studio", "Desktop Snow")
    if not stored.contains("snowman_x_ratio") or not stored.contains("snowman_y_ratio"):
        return None
    try:
        return (str(stored.value("snowman_screen", "")),
                float(stored.value("snowman_x_ratio", 1.0)),
                float(stored.value("snowman_y_ratio", 1.0)))
    except (TypeError, ValueError):
        return None


def save_snowman_position(position):
    screen_name, x_ratio, y_ratio = position
    stored = QSettings("Irla Studio", "Desktop Snow")
    stored.setValue("snowman_screen", screen_name)
    stored.setValue("snowman_x_ratio", x_ratio)
    stored.setValue("snowman_y_ratio", y_ratio)
    stored.sync()


class Snow(QWidget):
    def __init__(self, screen, sprites, config):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setGeometry(screen.geometry())
        area = screen.availableGeometry()
        self.roof = area.top() - screen.geometry().top()
        self.ground = area.bottom() - screen.geometry().top() + 1
        self.sprites, self.config = sprites, config
        self.piles, self.surfaces = {}, []
        self._click_through = True
        self.clumps, self.slides, self.rain_streaks = [], {}, []
        self.fullscreen = self.paused = False
        self.t, self.mouse, self.wind_x, self.was_down = 0.0, None, 0.0, False
        self.flakes = [self.flake(random.uniform(0, self.height())) for _ in range(FLAKE_CAP)]
        self.balls = Balls(self)
        self.show()
        system.keep_on_top(self)
        system.click_through(self, True)
        system.set_capture_visible(self, not config["hide_capture"])

    @property
    def weather(self):
        return [self.config["mode"]] + ([self.config["mix"]] if self.config["mix"] else [])

    def flake(self, y=-10, kind=None):
        kind = kind or random.choice(self.weather)
        if kind == "Rain":
            speed = random.uniform(520, 900)
            life = 30.0
        elif kind == "Autumn leaves":
            speed = random.uniform(28, 58)
            life = random.uniform(13, 28)
        elif kind == "Cherry blossom":
            speed = random.uniform(20, 45)
            life = random.uniform(10, 22)
        else:
            speed = random.uniform(22, 56)
            life = 100.0
        return [random.uniform(0, self.width()), y, speed, random.uniform(0, 6.28),
                random.randrange(4), 0.0, kind, random.uniform(0, 360),
                random.uniform(-100, 100), life]

    def pile(self, key, width):
        n = max(3, int(width // STEP) + 1)
        if len(self.piles.get(key, ())) != n:
            self.piles[key] = [0.0] * n
        return self.piles[key]

    def set_click_through(self, enabled):
        enabled = bool(enabled)
        if self._click_through == enabled:
            return
        system.click_through(self, enabled)
        self._click_through = enabled

    def set_interaction_cursor(self, interactive, pressed):
        shape = (Qt.ClosedHandCursor if pressed else Qt.OpenHandCursor) \
            if interactive else Qt.ArrowCursor
        if self.cursor().shape() != shape:
            self.setCursor(shape)

    def scan(self):
        wins = system.list_windows(self)
        live_handles = {handle for handle, _bounds in wins}
        fg = system.foreground()
        self.fullscreen = any(h == fg and l <= 0 and t <= 0 and r >= self.width()
                              and b >= self.height() for h, (l, t, r, b) in wins)
        self.paused = self.fullscreen and self.config["pause_fullscreen"]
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
        for handle in tuple(self.piles):
            if handle != "floor" and handle not in live_handles:
                del self.piles[handle]

    def under(self, x, y):
        for key, pile, left, top, segs in self.surfaces:
            i = int((x - left) // STEP)
            if (0 <= i < len(pile) and pile[i] > 1.5 and top - pile[i] - 7 <= y <= top + 2
                    and any(a <= x <= b for a, b in segs)):
                return key, i

    def surface_at(self, x, old_y, new_y, use_pile=True):
        for surface in self.surfaces:
            key, pile, left, top, segs = surface
            if not any(a <= x <= b for a, b in segs):
                continue
            i = min(max(int((x - left) // STEP), 0), len(pile) - 1)
            edge = top - pile[i] if use_pile else top
            if old_y <= edge <= new_y:
                return surface

    def tick(self, dt):
        if self.paused:
            return
        self.t += dt
        pos = self.mapFromGlobal(QCursor.pos())
        mx, my = pos.x(), pos.y()
        vx = (mx - self.mouse[0]) / dt if self.mouse and dt else 0.0
        self.mouse = (mx, my)
        self.wind_x += (max(-900, min(900, vx)) - self.wind_x) * min(1, dt * 8)

        down = system.buttons()[0] if self.config["interaction"] else False
        pressed = down and not self.was_down
        ball = None if self.fullscreen or not self.config["interaction"] else self.balls.at(mx, my)
        if self.config["interaction"] and not self.fullscreen:
            self.balls.tick(mx, my, down, pressed, dt)
        hit = None if self.fullscreen or ball or self.balls.held or not self.config["interaction"] else self.under(mx, my)
        if hit and (pressed or abs(vx) >= 900):
            key, i = hit
            reach = 40 if down and not self.was_down else 14
            old = self.slides.get(key)
            if not old or abs(old[0] - i) > 6 or reach > old[2]:
                self.slides[key] = [i, 0.0, reach]
        self.was_down = down
        grab = bool(hit or ball or self.balls.held)
        self.set_click_through(not grab)
        self.set_interaction_cursor(grab, down)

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

        for drop in self.rain_streaks:
            drop[1] += drop[2] * dt
            drop[4] -= dt * .72
        self.rain_streaks = [d for d in self.rain_streaks if d[4] > 0 and d[1] < self.height()]

        breeze = math.sin(self.t * .13) * 14 + math.sin(self.t * .41) * 7
        ambient = breeze + self.config["wind"] * 1.6
        count = max(20, min(FLAKE_CAP, round(130 * self.config["intensity"])))
        for n, f in enumerate(self.flakes[:count]):
            kind = f[6]
            if kind not in self.weather:
                self.flakes[n] = self.flake()
                continue
            dx, dy = f[0] - mx, f[1] - my
            near = max(0.0, 1 - math.hypot(dx, dy) / 90) if self.config["interaction"] else 0.0
            f[5] += (math.copysign(120, dx) + self.wind_x * .5) * near * dt * 4
            f[5] *= .96 ** (dt * 60)
            old = f[1]
            if kind == "Rain":
                f[1] += f[2] * dt
                f[0] = (f[0] + (ambient * .12 + self.config["wind"] * .55) * dt) % self.width()
            else:
                f[1] += f[2] * dt
                f[0] = (f[0] + (math.sin(self.t * .9 + f[3]) * 11 + ambient + f[5]) * dt) % self.width()
                f[7] += f[8] * dt * (1.2 if kind == "Autumn leaves" else .55)
                f[9] -= dt

            if kind == "Rain":
                hit_surface = self.surface_at(f[0], old, f[1], use_pile=False)
                if hit_surface:
                    if hit_surface[0] != "floor":
                        _key, _pile, left, top, _segs = hit_surface
                        self.rain_streaks.append([f[0], top, random.uniform(85, 145),
                                                  random.uniform(12, 25), 1.0])
                    self.flakes[n] = self.flake()
                elif f[1] > self.ground:
                    self.flakes[n] = self.flake()
            elif f[9] <= 0 or self.land(f[0], old, f[1]) or f[1] > self.ground:
                self.flakes[n] = self.flake()

        for pile in self.piles.values():
            k = min(.25, dt * 2)
            prev = pile[0]
            for i in range(1, len(pile) - 1):
                here = pile[i]
                decay = dt * .22 if self.config["melt"] else 0.0
                pile[i] = max(0.0, here + ((prev + pile[i + 1]) / 2 - here) * k - .02 * dt - decay)
                prev = here
        self.update()

    def land(self, x, old_y, new_y):
        hit = self.surface_at(x, old_y, new_y)
        if not hit:
            return False
        _key, pile, left, _top, _segs = hit
        i = min(max(int((x - left) // STEP), 0), len(pile) - 1)
        for d in range(-3, 4):
            if 0 < i + d < len(pile) - 1:
                pile[i + d] = min(MAX_PILE, pile[i + d] + 1.3 * math.exp(-d * d / 3))
        return True

    def paint_particle(self, p, f):
        x, y, _speed, _phase, idx, _vx, kind, angle, _spin, _life = f
        if kind == "Snow":
            pm = self.sprites[idx]
            p.drawPixmap(QPointF(x - pm.width() / 2, y - pm.height() / 2), pm)
            return
        if kind == "Rain":
            p.setPen(QPen(QColor(177, 220, 255, 180), 1.25, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, y - 8), QPointF(x + self.config["wind"] * .025, y + 2))
            return

        palette = ((221, 119, 45), (239, 160, 62), (186, 76, 40), (250, 199, 109))
        if kind == "Cherry blossom":
            palette = ((252, 188, 208), (245, 157, 188), (255, 220, 228), (228, 142, 174))
        rgb = palette[idx]
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        size = 2.1 + idx * .65
        if kind == "Autumn leaves":
            shape = QPainterPath(QPointF(0, -size * 1.7))
            shape.cubicTo(size * 1.1, -size * 1.2, size * 1.25, size * .6, 0, size * 1.5)
            shape.cubicTo(-size * 1.25, size * .6, -size * 1.1, -size * 1.2, 0, -size * 1.7)
            p.setPen(QPen(QColor(255, 232, 192, 100), .6))
            p.setBrush(QColor(*rgb, 235))
            p.drawPath(shape)
            p.setPen(QPen(QColor(255, 239, 207, 150), .55))
            p.drawLine(QPointF(0, -size), QPointF(0, size))
        else:
            shape = QPainterPath(QPointF(0, -size * 1.5))
            shape.cubicTo(size * .95, -size * .7, size * .9, size * .9, 0, size * 1.4)
            shape.cubicTo(-size * .9, size * .9, -size * .95, -size * .7, 0, -size * 1.5)
            alpha = max(45, min(235, int(235 * min(1, f[9] / 2.5))))
            p.setPen(QPen(QColor(255, 255, 255, alpha // 2), .55))
            p.setBrush(QColor(*rgb, alpha))
            p.drawPath(shape)
        p.restore()

    def paintEvent(self, _):
        if self.paused:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self.config["opacity"] / 100)
        pile_color = QColor(248, 251, 255, 245)
        edge_color = QColor(140, 175, 215, 140)
        if self.config["mode"] == "Autumn leaves":
            pile_color, edge_color = QColor(233, 177, 91, 225), QColor(151, 88, 41, 145)
        elif self.config["mode"] == "Cherry blossom":
            pile_color, edge_color = QColor(255, 218, 229, 235), QColor(208, 135, 163, 155)
        if any(kind != "Rain" for kind in self.weather):
            p.setPen(QPen(edge_color, 1))
            p.setBrush(pile_color)
            for _key, pile, left, top, segs in self.surfaces:
                for a, b in segs:
                    first = max(int((a - left) // STEP), 0)
                    last = min(int((b - left) // STEP), len(pile) - 1)
                    if last - first < 2:
                        continue
                    path = QPainterPath(QPointF(left + first * STEP, top))
                    for i in range(first, last):
                        path.quadTo(left + i * STEP, top - pile[i],
                                    left + (i + .5) * STEP, top - (pile[i] + pile[i + 1]) / 2)
                    path.lineTo(left + last * STEP, top)
                    p.drawPath(path)
        p.setPen(Qt.NoPen)
        for x, y, _vx, _vy, r, life in self.clumps:
            p.setBrush(QColor(240, 247, 255, int(255 * min(1, life))))
            p.drawEllipse(QPointF(x, y), r, r)
        for x, y, _speed, length, life in self.rain_streaks:
            alpha = max(0, min(150, int(150 * life)))
            p.setPen(QPen(QColor(161, 208, 247, alpha), 1.5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, y - length), QPointF(x + 1, y))
        if "Snow" in self.weather:
            self.balls.paint(p)
        for f in self.flakes[:max(20, min(FLAKE_CAP, round(130 * self.config["intensity"])))]:
            self.paint_particle(p, f)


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


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Desktop Snow")
    app.setOrganizationName("Irla Studio")
    app.setQuitOnLastWindowClosed(False)
    sprites = [sprite(*v) for v in ((2, 180), (3, 215), (4, 240), (6, 200))]
    config = load_preferences()
    layers = [Snow(screen, sprites, config) for screen in app.screens()]

    tray = QSystemTrayIcon(QIcon(sprite(16, 255)), app)
    tray.setToolTip("Desktop Snow · weather for your desktop")
    menu = QMenu()
    on = menu.addAction("Weather on")
    on.setCheckable(True)
    on.setChecked(True)

    def persist(values):
        config.update(values)
        stored = QSettings("Irla Studio", "Desktop Snow")
        for key, value in values.items():
            stored.setValue(key, value)
        stored.sync()
        for layer in layers:
            layer.config = config
            system.set_capture_visible(layer, not config["hide_capture"])
            if "Snow" not in layer.weather:
                layer.balls = Balls(layer)
            if "Rain" not in layer.weather:
                layer.rain_streaks.clear()
            layer.update()
        sync_weather_actions()
        button.setVisible(not (config["pause_fullscreen"] and any(w.fullscreen for w in layers)))

    def switch(enabled):
        for layer in layers:
            layer.set_click_through(True)
            layer.setVisible(enabled)
            if not enabled:
                layer.piles.clear()
                layer.clumps.clear()
                layer.slides.clear()
                layer.rain_streaks.clear()
                layer.balls = Balls(layer)
                layer.scan()
            else:
                system.keep_on_top(layer)
        system.keep_on_top(button)

    on.toggled.connect(switch)
    menu.addSeparator()

    weather_menu = menu.addMenu("Weather mode")
    weather_group = QActionGroup(weather_menu)
    weather_group.setExclusive(True)

    def change_mode(name):
        mix = "" if config["mix"] == name else config["mix"]
        persist({"mode": name, "mix": mix})
        sync_weather_actions()

    weather_actions = {}
    for name in WEATHER:
        action = weather_menu.addAction(name)
        action.setCheckable(True)
        weather_group.addAction(action)
        action.triggered.connect(lambda _checked=False, value=name: change_mode(value))
        weather_actions[name] = action

    mix_menu = menu.addMenu("Blend with")
    mix_group = QActionGroup(mix_menu)
    mix_group.setExclusive(True)
    mix_actions = {}
    for name in ("",) + WEATHER:
        action = mix_menu.addAction(name or "Off")
        action.setCheckable(True)
        mix_group.addAction(action)
        action.triggered.connect(lambda _checked=False, value=name: change_mix(value))
        mix_actions[name] = action

    def change_mix(name):
        persist({"mix": "" if name == config["mode"] else name})
        sync_weather_actions()

    def sync_weather_actions():
        for name, action in weather_actions.items():
            action.setChecked(name == config["mode"])
        for name, action in mix_actions.items():
            action.setChecked(name == config["mix"])
            action.setEnabled(name == "" or name != config["mode"])

    sync_weather_actions()
    presets = menu.addMenu("Intensity")
    for caption, intensity, wind in (("Soft snowfall", .55, -12),
                                     ("Classic", 1.0, 0),
                                     ("Winter wonderland", 1.7, 58)):
        action = presets.addAction(caption)
        action.triggered.connect(lambda _checked=False, i=intensity, w=wind:
                                 persist({"intensity": i, "wind": w}))
    menu.addSeparator()

    def open_preferences():
        was_enabled = on.isChecked()
        for layer in layers:
            layer.setVisible(False)
        dialog = PreferencesDialog(config, persist)
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowStaysOnTopHint)
        try:
            dialog.exec()
        finally:
            for layer in layers:
                layer.setVisible(was_enabled)
                if was_enabled:
                    system.keep_on_top(layer)

    def request_close():
        button.state = button.CONFIRMING
        dialog = QMessageBox(
            QMessageBox.Question,
            "Close Spark24?",
            "This will stop the weather and close the snowman control.",
            QMessageBox.Yes | QMessageBox.No,
            button,
        )
        dialog.setDefaultButton(QMessageBox.No)
        dialog.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        if dialog.exec() == QMessageBox.Yes:
            app.quit()
        else:
            button.confirmation_finished()

    menu.addAction("Preferences…").triggered.connect(open_preferences)
    menu.addAction("Restore snowman position").triggered.connect(
        lambda: button.restore_default_position())
    menu.addSeparator()
    menu.addAction("Quit Desktop Snow").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.show()
    button = Toggle(app.primaryScreen(), on, open_preferences, request_close,
                    load_snowman_position(), save_snowman_position)

    clock = QElapsedTimer()
    clock.start()

    def frame():
        dt = min(clock.nsecsElapsed() / 1e9, .05)
        clock.restart()
        for layer in layers:
            if layer.isVisible():
                layer.tick(dt)

    def rescan():
        for layer in layers:
            layer.scan()
            if layer.isVisible():
                system.keep_on_top(layer)
        button.setVisible(not (config["pause_fullscreen"] and any(w.fullscreen for w in layers)))
        system.keep_on_top(button)

    rescan()
    timers = []
    for fn, ms in ((frame, 16), (rescan, 100)):
        timer = QTimer()
        timer.setTimerType(Qt.PreciseTimer)
        timer.timeout.connect(fn)
        timer.start(ms)
        timers.append(timer)

    def show_first_use_tip():
        stored = QSettings("Irla Studio", "Desktop Snow")
        if stored.value("snowman_tip_shown", False, type=bool):
            return
        stored.setValue("snowman_tip_shown", True)
        stored.sync()
        QMessageBox.information(
            button,
            "Meet your desktop snowman",
            "Click to turn the weather on or off. Double-click to open Preferences. "
            "Drag the snowman to move it. Hold it for 1.5 seconds to close Spark24.",
            QMessageBox.Ok,
        )

    def shutdown():
        for timer in timers:
            timer.stop()
        button.shutdown()
        tray.hide()
        for layer in layers:
            layer.set_click_through(True)
            layer.hide()
            layer.close()

    app.aboutToQuit.connect(shutdown)
    QTimer.singleShot(700, show_first_use_tip)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
