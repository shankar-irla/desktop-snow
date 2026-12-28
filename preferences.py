"""Small, live settings panel for Desktop Snow."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton,
    QSlider, QVBoxLayout,
)

WEATHER = ("Snow", "Autumn leaves", "Rain", "Cherry blossom")


class PreferencesDialog(QDialog):
    def __init__(self, values, changed, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Desktop Snow · Preferences")
        self.setMinimumWidth(460)
        self.setModal(True)
        self.values, self.changed = dict(values), changed
        self.setStyleSheet("""
            QDialog { background: #101827; color: #edf4ff; }
            QLabel { color: #dbe6f7; }
            QLabel#title { font-size: 24px; font-weight: 700; color: #f6f9ff; }
            QLabel#subtle { color: #91a2bb; }
            QLabel#value { color: #c2dcff; font-weight: 600; }
            QFrame#card { background: #17243a; border: 1px solid #293a55; border-radius: 14px; }
            QComboBox { background: #202f47; color: #f2f6fc; border: 1px solid #384c69; border-radius: 8px; padding: 8px 10px; min-height: 22px; }
            QComboBox::drop-down { border: 0; width: 26px; }
            QComboBox QAbstractItemView { background: #202f47; color: #f2f6fc; selection-background-color: #35547c; }
            QSlider::groove:horizontal { height: 5px; border-radius: 2px; background: #34445d; }
            QSlider::sub-page:horizontal { background: #8fc6ff; border-radius: 2px; }
            QSlider::handle:horizontal { width: 16px; margin: -6px 0; border-radius: 8px; background: #e7f3ff; border: 2px solid #77b6f5; }
            QCheckBox { spacing: 10px; color: #dbe6f7; }
            QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #526781; border-radius: 5px; background: #202f47; }
            QCheckBox::indicator:checked { background: #8fc6ff; border-color: #8fc6ff; }
            QPushButton { background: #253752; color: #dceaff; border: 1px solid #3a5271; border-radius: 9px; padding: 8px 13px; }
            QPushButton:hover { background: #304967; }
            QPushButton#done { background: #b9dcff; color: #142238; border: 0; font-weight: 700; padding-left: 22px; padding-right: 22px; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)
        title = QLabel("Make the moment yours")
        title.setObjectName("title")
        root.addWidget(title)
        subtitle = QLabel("A little atmosphere, tuned to your desktop.")
        subtitle.setObjectName("subtle")
        root.addWidget(subtitle)

        weather = self.card()
        weather_layout = QVBoxLayout(weather)
        weather_layout.setContentsMargins(16, 14, 16, 15)
        weather_layout.setSpacing(9)
        heading = QLabel("WEATHER")
        heading.setStyleSheet("color:#8fa6c3;font-size:10px;font-weight:700;letter-spacing:1.3px")
        weather_layout.addWidget(heading)
        self.mode = QComboBox()
        self.mode.addItems(WEATHER)
        self.mode.setCurrentText(self.values["mode"])
        weather_layout.addWidget(self.mode)
        mix_row = QHBoxLayout()
        mix_label = QLabel("Blend with")
        mix_label.setObjectName("subtle")
        mix_row.addWidget(mix_label)
        mix_row.addStretch(1)
        self.mix = QComboBox()
        self.mix.addItem("Off", "")
        for name in WEATHER:
            if name != self.values["mode"]:
                self.mix.addItem(name, name)
        idx = self.mix.findData(self.values.get("mix", ""))
        self.mix.setCurrentIndex(max(0, idx))
        self.mix.setMinimumWidth(190)
        mix_row.addWidget(self.mix)
        weather_layout.addLayout(mix_row)
        root.addWidget(weather)

        tuning = self.card()
        tuning_layout = QVBoxLayout(tuning)
        tuning_layout.setContentsMargins(16, 14, 16, 14)
        tuning_layout.setSpacing(12)
        heading = QLabel("FEEL")
        heading.setStyleSheet("color:#8fa6c3;font-size:10px;font-weight:700;letter-spacing:1.3px")
        tuning_layout.addWidget(heading)
        self.intensity, self.intensity_value = self.slider_row(
            tuning_layout, "Intensity", 25, 180, int(self.values["intensity"] * 100), "%")
        self.wind, self.wind_value = self.slider_row(
            tuning_layout, "Wind", -100, 100, int(self.values["wind"]), "")
        self.opacity, self.opacity_value = self.slider_row(
            tuning_layout, "Opacity", 20, 100, int(self.values["opacity"]), "%")
        root.addWidget(tuning)

        behavior = self.card()
        behavior_layout = QVBoxLayout(behavior)
        behavior_layout.setContentsMargins(16, 12, 16, 12)
        behavior_layout.setSpacing(10)
        heading = QLabel("DESKTOP")
        heading.setStyleSheet("color:#8fa6c3;font-size:10px;font-weight:700;letter-spacing:1.3px")
        behavior_layout.addWidget(heading)
        self.interaction = self.checkbox("Play with the flakes and drifts", "interaction")
        self.melt = self.checkbox("Let settled snow slowly melt", "melt")
        self.pause_fullscreen = self.checkbox("Pause over full-screen apps", "pause_fullscreen")
        self.hide_capture = self.checkbox("Hide effects in screenshots and screen sharing", "hide_capture")
        for check in (self.interaction, self.melt, self.pause_fullscreen, self.hide_capture):
            behavior_layout.addWidget(check)
        root.addWidget(behavior)

        presets = QHBoxLayout()
        presets.addWidget(QLabel("Quick mood"))
        presets.addStretch(1)
        for caption, intensity, wind in (("Soft", .55, -12), ("Classic", 1.0, 0), ("Blizzard", 1.7, 58)):
            button = QPushButton(caption)
            button.clicked.connect(lambda _=False, a=intensity, w=wind: self.set_preset(a, w))
            presets.addWidget(button)
        root.addLayout(presets)

        footer = QHBoxLayout()
        reset = QPushButton("Restore defaults")
        reset.clicked.connect(self.reset_defaults)
        footer.addWidget(reset)
        footer.addStretch(1)
        done = QPushButton("Done")
        done.setObjectName("done")
        done.clicked.connect(self.accept)
        footer.addWidget(done)
        root.addLayout(footer)

        self.mode.currentTextChanged.connect(self.mode_changed)
        self.mix.currentIndexChanged.connect(self.emit_change)
        for slider in (self.intensity, self.wind, self.opacity):
            slider.valueChanged.connect(self.emit_change)
        for check in (self.interaction, self.melt, self.pause_fullscreen, self.hide_capture):
            check.stateChanged.connect(self.emit_change)

    @staticmethod
    def card():
        frame = QFrame()
        frame.setObjectName("card")
        return frame

    @staticmethod
    def slider_row(layout, title, minimum, maximum, value, suffix):
        row = QHBoxLayout()
        label = QLabel(title)
        label.setMinimumWidth(80)
        row.addWidget(label)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setValue(value)
        row.addWidget(slider, 1)
        value_label = QLabel()
        value_label.setObjectName("value")
        value_label.setMinimumWidth(48)
        value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(value_label)
        def update(number):
            shown = f"{number:+d}" if title == "Wind" else f"{number}{suffix}"
            value_label.setText(shown)
        slider.valueChanged.connect(update)
        update(value)
        layout.addLayout(row)
        return slider, value_label

    def checkbox(self, text, key):
        check = QCheckBox(text)
        check.setChecked(bool(self.values[key]))
        return check

    def state(self):
        mode = self.mode.currentText()
        mix = self.mix.currentData()
        return {
            "mode": mode,
            "mix": "" if mix == mode else mix,
            "intensity": self.intensity.value() / 100,
            "wind": self.wind.value(),
            "opacity": self.opacity.value(),
            "interaction": self.interaction.isChecked(),
            "melt": self.melt.isChecked(),
            "pause_fullscreen": self.pause_fullscreen.isChecked(),
            "hide_capture": self.hide_capture.isChecked(),
        }

    def emit_change(self, *_):
        self.changed(self.state())

    def mode_changed(self, mode):
        chosen = self.mix.currentData()
        self.mix.blockSignals(True)
        self.mix.clear()
        self.mix.addItem("Off", "")
        for name in WEATHER:
            if name != mode:
                self.mix.addItem(name, name)
        idx = self.mix.findData(chosen)
        self.mix.setCurrentIndex(max(0, idx))
        self.mix.blockSignals(False)
        self.emit_change()

    def set_preset(self, intensity, wind):
        self.intensity.setValue(round(intensity * 100))
        self.wind.setValue(wind)

    def reset_defaults(self):
        self.mode.setCurrentText("Snow")
        self.mix.setCurrentIndex(0)
        self.intensity.setValue(100)
        self.wind.setValue(0)
        self.opacity.setValue(100)
        self.interaction.setChecked(True)
        self.melt.setChecked(False)
        self.pause_fullscreen.setChecked(True)
        self.hide_capture.setChecked(True)
        self.emit_change()
