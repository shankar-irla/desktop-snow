"""Regression tests for the floating snowman interaction state machine."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QAction, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from effects import Toggle


class ToggleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.action = QAction("Weather on")
        self.action.setCheckable(True)
        self.action.setChecked(True)
        self.double_clicks = []
        self.long_presses = []
        self.saved_positions = []
        self.screen = self.app.primaryScreen()
        self.button = Toggle(
            self.screen,
            self.action,
            lambda: self.double_clicks.append(True),
            lambda: self.long_presses.append(True),
            position_changed=self.saved_positions.append,
        )
        self.button.show()
        self.app.processEvents()
        self.center = self.button.rect().center()
        self.click_interval = self.app.styleHints().mouseDoubleClickInterval()

    def tearDown(self):
        self.button.shutdown()
        self.button.deleteLater()
        self.app.processEvents()

    def test_single_click_toggles_after_double_click_window(self):
        QTest.mouseClick(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(self.click_interval + 80)
        self.assertFalse(self.action.isChecked())

    def test_double_click_opens_preferences_without_toggling(self):
        QTest.mouseClick(self.button, Qt.LeftButton, pos=self.center)
        QTest.mouseDClick(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(self.click_interval + 80)
        self.assertTrue(self.action.isChecked())
        self.assertEqual(self.double_clicks, [True])

    def test_early_release_is_a_click_not_a_long_press(self):
        QTest.mousePress(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(180)
        QTest.mouseRelease(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(self.click_interval + 80)
        self.assertFalse(self.action.isChecked())
        self.assertEqual(self.long_presses, [])

    def test_long_press_fires_once_without_toggling(self):
        QTest.mousePress(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(400)
        self.assertGreater(self.button._progress, 0.0)
        self.assertLess(self.button._progress, 1.0)
        QTest.qWait(Toggle.LONG_PRESS_MS - 400 + 120)
        self.assertEqual(self.long_presses, [True])
        self.assertEqual(self.button.state, Toggle.LONG_PRESS)
        QTest.mouseRelease(self.button, Qt.LeftButton, pos=self.center)
        QTest.qWait(self.click_interval + 80)
        self.assertTrue(self.action.isChecked())

    def test_saved_position_restores_relative_to_its_screen(self):
        position = (self.screen.name(), 0.5, 0.5)
        restored = Toggle(self.screen, self.action, saved_position=position)
        area = self.screen.availableGeometry()
        expected_x = area.left() + round(0.5 * (area.width() - restored.width()))
        expected_y = area.top() + round(0.5 * (area.height() - restored.height()))
        self.assertEqual(restored.pos().x(), expected_x)
        self.assertEqual(restored.pos().y(), expected_y)
        restored.shutdown()
        restored.deleteLater()

    def test_drag_moves_saves_and_stays_on_usable_screen(self):
        start = self.button.frameGeometry().topLeft()
        local = QPointF(12, 12)
        global_pos = QPointF(start.x() + 12, start.y() + 12)
        self.button.mousePressEvent(QMouseEvent(
            QEvent.MouseButtonPress, local, global_pos,
            Qt.LeftButton, Qt.LeftButton, Qt.NoModifier,
        ))
        moved_global = global_pos + QPointF(-110, -90)
        self.button.mouseMoveEvent(QMouseEvent(
            QEvent.MouseMove, QPointF(0, 0), moved_global,
            Qt.NoButton, Qt.LeftButton, Qt.NoModifier,
        ))
        self.assertEqual(self.button.state, Toggle.DRAGGING)
        self.assertNotEqual(self.button.frameGeometry().topLeft(), start)
        self.button.mouseReleaseEvent(QMouseEvent(
            QEvent.MouseButtonRelease, QPointF(0, 0), moved_global,
            Qt.LeftButton, Qt.NoButton, Qt.NoModifier,
        ))
        self.assertEqual(self.button.state, Toggle.IDLE)
        self.assertTrue(self.saved_positions)
        self.assertTrue(self.screen.availableGeometry().contains(self.button.frameGeometry()))

    def test_focus_loss_cancels_a_press(self):
        QTest.mousePress(self.button, Qt.LeftButton, pos=self.center)
        self.button.event(QEvent(QEvent.WindowDeactivate))
        self.assertEqual(self.button.state, Toggle.IDLE)
        self.assertFalse(self.button.hold_timer.isActive())

    def test_shutdown_stops_timers_and_hides_button(self):
        QTest.mousePress(self.button, Qt.LeftButton, pos=self.center)
        self.button.shutdown()
        self.assertFalse(self.button.isVisible())
        self.assertFalse(self.button.hold_timer.isActive())
        self.assertFalse(self.button.progress_timer.isActive())
        self.assertFalse(self.button.single_click.isActive())


if __name__ == "__main__":
    unittest.main()
