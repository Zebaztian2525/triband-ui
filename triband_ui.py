import sys
import math
import subprocess
import re
import json
import os
import mido
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QPushButton, QShortcut, QFileDialog, QSizePolicy
)
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QLinearGradient, QRadialGradient, QKeySequence, QIcon

PORT_NAME = "Triband UI"
METER_IN_NAME = "Triband UI Meter In"
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "triband-ui")
os.makedirs(os.path.join(CONFIG_DIR, "presets"), exist_ok=True)
STATE_FILE = os.path.join(CONFIG_DIR, "default.json")
PROJECT_DIR = os.path.join(CONFIG_DIR, "presets")
LAST_FILE = os.path.join(CONFIG_DIR, "last.txt")
GLOBAL_KNOBS = ("Input Gain", "Output Gain", "Mix")
GLOBAL_CCS = {29, 30, 31, 69}
MODE_VALUES = {0: 0, 1: 64, 2: 127}

# CC number for each control. Per-band and crossover controls are sent on the
# channel of the current mode (1 = STEREO, 2 = MID, 3 = SIDE); GLOBAL_CCS always on channel 1.
CC_MAP = {
    "Lo Gain": 20, "Mid Gain": 21, "Hi Gain": 22,
    "Lo Freq": 23, "Hi Freq": 24,
    "Mix": 29, "Input Gain": 30, "Output Gain": 31, "Mode": 69,
    "Lo Threshold": 32, "Mid Threshold": 25, "Hi Threshold": 35,
    "Lo Attack": 33, "Mid Attack": 27, "Hi Attack": 36,
    "Lo Release": 34, "Mid Release": 28, "Hi Release": 37,
    "Lo Ratio": 40, "Mid Ratio": 41, "Hi Ratio": 42,
    "Lo Knee": 43, "Mid Knee": 44, "Hi Knee": 45,
    "Lo Relax": 46, "Mid Relax": 47, "Hi Relax": 48,
    "Lo Auto Timing": 49, "Mid Auto Timing": 50, "Hi Auto Timing": 51,
    "Lo Character": 52, "Mid Character": 53, "Hi Character": 54,
    "Lo GR Mode": 55, "Mid GR Mode": 56, "Hi GR Mode": 57,
    "Lo Mute": 60, "Lo Byp": 61, "Mid Mute": 62,
    "Mid Byp": 63, "Hi Mute": 64, "Hi Byp": 65,
    "BIG": 66, "AIR": 67,
    "Lo Makeup": 73, "Mid Makeup": 74, "Hi Makeup": 75,
    "Lo VCA": 76, "Mid VCA": 77, "Hi VCA": 78,
    "Lo Input": 79, "Mid Input": 80, "Hi Input": 81,
}


class Knob(QWidget):
    """Custom-painted rotary knob, black or grey, with a yellow pointer."""
    valueChanged = pyqtSignal(int)

    def __init__(self, label_text="", sub_text="", size=54, is_grey=False, cc_num=None, default_value=64, parent=None):
        super().__init__(parent)
        self.label_text = label_text
        self.sub_text = sub_text
        self.knob_size = size
        self.is_grey = is_grey
        self.cc_num = cc_num
        self.default_value = default_value
        self.value = default_value  # 0 - 127
        self.min_val = 0
        self.max_val = 127
        self._last_y = 0

        self.setFixedSize(size + 36, size + 42)
        self.setCursor(Qt.PointingHandCursor)
        # Keep Qt from turning right-clicks into a context menu
        self.setContextMenuPolicy(Qt.PreventContextMenu)

    def setValue(self, val, force_emit=False):
        val = max(self.min_val, min(self.max_val, int(val)))
        if val != self.value or force_emit:
            self.value = val
            self.update()
            self.valueChanged.emit(self.value)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._last_y = event.y()
            event.accept()
        elif event.button() == Qt.RightButton:
            # Right-click resets the knob to its default value
            self.setValue(self.default_value, force_emit=True)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            dy = self._last_y - event.y()
            self._last_y = event.y()
            self.setValue(self.value + dy)
            event.accept()

    def wheelEvent(self, event):
        delta = 4 if event.angleDelta().y() > 0 else -4
        self.setValue(self.value + delta)
        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        cx = w / 2
        cy = (self.knob_size / 2) + 18
        r = self.knob_size / 2

        # 1. Label above the knob
        painter.setPen(QColor("#E2E4E6"))
        font = QFont("Arial", 8, QFont.Bold)
        painter.setFont(font)
        painter.drawText(QRectF(0, 0, w, 16), Qt.AlignCenter, self.label_text)

        # 2. Scale ticks around the knob
        painter.setPen(QPen(QColor("#B0B5BA"), 1.5))
        for i in range(11):
            angle_deg = 225 - (i / 10.0) * 270
            rad = math.radians(angle_deg)
            x1 = cx + (r + 4) * math.cos(rad)
            y1 = cy - (r + 4) * math.sin(rad)
            x2 = cx + (r + 7) * math.cos(rad)
            y2 = cy - (r + 7) * math.sin(rad)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 3. Drop shadow
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 140))
        painter.drawEllipse(QPointF(cx + 2, cy + 3), r, r)

        # 4. Outer knob body (black, or grey for the crossovers)
        grad = QRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 1.4)
        if self.is_grey:
            grad.setColorAt(0, QColor("#8D9297"))
            grad.setColorAt(1, QColor("#4A4E52"))
        else:
            grad.setColorAt(0, QColor("#3A3D40"))
            grad.setColorAt(1, QColor("#141517"))

        painter.setBrush(QBrush(grad))
        painter.setPen(QPen(QColor("#0D0E10"), 1.5))
        painter.drawEllipse(QPointF(cx, cy), r, r)

        # 5. Inner metal cap
        inner_r = r * 0.68
        inner_grad = QLinearGradient(cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r)
        if self.is_grey:
            inner_grad.setColorAt(0, QColor("#6E7378"))
            inner_grad.setColorAt(1, QColor("#3D4043"))
        else:
            inner_grad.setColorAt(0, QColor("#2B2D30"))
            inner_grad.setColorAt(1, QColor("#18191B"))
        painter.setBrush(QBrush(inner_grad))
        painter.setPen(QPen(QColor("#505458"), 0.8))
        painter.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

        # 6. Yellow pointer
        norm = (self.value - self.min_val) / (self.max_val - self.min_val)
        angle_deg = 225 - norm * 270
        rad = math.radians(angle_deg)

        px1 = cx + (r * 0.25) * math.cos(rad)
        py1 = cy - (r * 0.25) * math.sin(rad)
        px2 = cx + (r * 0.92) * math.cos(rad)
        py2 = cy - (r * 0.92) * math.sin(rad)

        painter.setPen(QPen(QColor("#F4D03F"), 3.2, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(px1, py1), QPointF(px2, py2))

        # 7. Unit text below (e.g. Hz, dB, Sec)
        if self.sub_text:
            painter.setPen(QColor("#A0A5AA"))
            painter.setFont(QFont("Arial", 7))
            painter.drawText(QRectF(0, cy + r + 5, w, 14), Qt.AlignCenter, self.sub_text)


class VUMeter(QWidget):
    """Analog-style VU meter with warm amber backlight."""
    def __init__(self, label="LEFT", parent=None):
        super().__init__(parent)
        self.label = label
        self.needle_pos = 0.35  # 0.0 to 1.0
        self.setFixedSize(195, 115)

    def setLevel(self, val_0_to_1):
        self.needle_pos = max(0.0, min(1.0, val_0_to_1))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Dark outer frame
        rect = QRectF(4, 4, self.width() - 8, self.height() - 22)
        painter.setBrush(QColor("#111214"))
        painter.setPen(QPen(QColor("#3E4246"), 2))
        painter.drawRoundedRect(rect, 4, 4)

        # Warm orange/yellow backlight
        inner = rect.adjusted(5, 5, -5, -5)
        grad = QRadialGradient(inner.center().x(), inner.bottom(), inner.width() * 0.85)
        grad.setColorAt(0.0, QColor("#FFF3B0"))
        grad.setColorAt(0.5, QColor("#F59E0B"))
        grad.setColorAt(1.0, QColor("#B45309"))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(inner, 2, 2)

        # VU scale arc
        cx = inner.center().x()
        cy = inner.bottom() + 28
        radius = 78

        painter.setPen(QPen(QColor("#222222"), 1.3))
        scale_rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        painter.drawArc(scale_rect, 52 * 16, 76 * 16)

        # Red +dB zone on the right
        painter.setPen(QPen(QColor("#B91C1C"), 2.5))
        painter.drawArc(scale_rect, 52 * 16, 22 * 16)

        # Scale numbers and "VU" text
        painter.setPen(QColor("#1F2937"))
        painter.setFont(QFont("Arial", 7, QFont.Bold))
        painter.drawText(QRectF(inner.left() + 14, inner.top() + 12, 150, 15), Qt.AlignCenter, "20  10  7  5  3   0    3")
        painter.setFont(QFont("Arial", 9, QFont.Bold))
        painter.drawText(QRectF(inner.left(), inner.top() + 36, inner.width(), 20), Qt.AlignCenter, "VU")

        # Needle
        angle_deg = 126 - (self.needle_pos * 72)
        rad = math.radians(angle_deg)
        nx = cx + (radius + 6) * math.cos(rad)
        ny = cy - (radius + 6) * math.sin(rad)

        painter.setPen(QPen(QColor("#111111"), 1.8))
        painter.drawLine(QPointF(cx, inner.bottom()), QPointF(nx, ny))

        # Black mask over the needle pivot
        painter.setBrush(QColor("#181A1C"))
        painter.setPen(Qt.NoPen)
        painter.drawRect(QRectF(inner.left(), inner.bottom() - 8, inner.width(), 10))

        # Label below the meter (LEFT / RIGHT)
        painter.setPen(QColor("#D1D5DB"))
        painter.setFont(QFont("Arial", 8, QFont.Bold))
        painter.drawText(QRectF(0, self.height() - 16, self.width(), 16), Qt.AlignCenter, self.label)


class ToggleSwitch(QWidget):
    """Metal toggle switch with an LED."""
    toggled = pyqtSignal(bool)

    def __init__(self, top_label="OFF", bottom_label="ON", led_color="#22C55E", default_state=True, parent=None):
        super().__init__(parent)
        self.top_label = top_label
        self.bottom_label = bottom_label
        self.led_color = led_color
        self.default_state = default_state
        self.state = default_state
        self.setFixedSize(46, 68)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.PreventContextMenu)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.state = not self.state
            self.update()
            self.toggled.emit(self.state)
            event.accept()
        elif event.button() == Qt.RightButton:
            # Right-click resets the switch to its default state
            self.state = self.default_state
            self.update()
            self.toggled.emit(self.state)
            event.accept()
        else:
            super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2

        painter.setPen(QColor("#D1D5DB"))
        painter.setFont(QFont("Arial", 7, QFont.Bold))
        painter.drawText(QRectF(0, 0, self.width(), 14), Qt.AlignCenter, self.top_label)

        # Nut around the switch
        painter.setBrush(QColor("#9CA3AF"))
        painter.setPen(QPen(QColor("#1F2937"), 1.5))
        painter.drawEllipse(QPointF(cx, 28), 7, 7)

        # The lever
        painter.setBrush(QColor("#E5E7EB"))
        tip_y = 36 if self.state else 20
        painter.drawEllipse(QPointF(cx, tip_y), 3.5, 4.5)

        # LED below
        led_rect = QRectF(cx - 4, 43, 8, 8)
        if self.state:
            painter.setBrush(QColor(self.led_color))
            painter.setPen(QPen(QColor("#86EFAC"), 1))
        else:
            painter.setBrush(QColor("#1F2937"))
            painter.setPen(QPen(QColor("#4B5563"), 1))
        painter.drawEllipse(led_rect)

        painter.setPen(QColor("#D1D5DB"))
        painter.drawText(QRectF(0, 53, self.width(), 14), Qt.AlignCenter, self.bottom_label)


class StatusSwitch(QWidget):
    """Three-position switch: MUTE (up) / ON (middle) / BYP (down)."""
    stateChanged = pyqtSignal(int)  # 0 = MUTE, 1 = ON, 2 = BYP

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = 1
        self.setFixedSize(46, 74)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.PreventContextMenu)

    def setState(self, new_state):
        if new_state != self.state:
            self.state = new_state
            self.update()
            self.stateChanged.emit(new_state)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            y = event.y()
            if y < 24:
                self.setState(0)
            elif y >= 38:
                self.setState(2)
            else:
                self.setState(1)
            event.accept()
        elif event.button() == Qt.RightButton:
            self.setState(1)
            event.accept()
        else:
            super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2

        painter.setPen(QColor("#D1D5DB"))
        painter.setFont(QFont("Arial", 7, QFont.Bold))
        painter.drawText(QRectF(0, 0, self.width(), 13), Qt.AlignCenter, "MUTE")
        painter.drawText(QRectF(0, 60, self.width(), 13), Qt.AlignCenter, "BYP")
        painter.setFont(QFont("Arial", 6, QFont.Bold))
        painter.drawText(QRectF(cx + 9, 24, 14, 12), Qt.AlignCenter, "ON")

        painter.setBrush(QColor("#9CA3AF"))
        painter.setPen(QPen(QColor("#1F2937"), 1.5))
        painter.drawEllipse(QPointF(cx, 30), 7, 7)

        tip_y = {0: 18, 1: 30, 2: 42}[self.state]
        painter.setBrush(QColor("#E5E7EB"))
        painter.drawEllipse(QPointF(cx, tip_y), 3.5, 4.5)

        led_colors = {0: "#EF4444", 1: "#22C55E", 2: "#EAB308"}
        painter.setBrush(QColor(led_colors[self.state]))
        painter.setPen(QPen(QColor("#111214"), 1))
        painter.drawEllipse(QRectF(cx - 4, 49, 8, 8))


class CycleButton(QPushButton):
    """Button that steps through options. Left-click = next, right-click = previous."""
    indexChanged = pyqtSignal(int)

    def __init__(self, items, parent=None):
        super().__init__(parent)
        self.items = items
        self.index = 0
        self.setFixedHeight(22)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setContextMenuPolicy(Qt.PreventContextMenu)
        self.setStyleSheet("""
            QPushButton {
                background-color: #181A1D; color: #D1D5DB; border: 1px solid #4B5563;
                border-radius: 4px; font-size: 9px; font-weight: bold; padding: 0 6px;
            }
            QPushButton:hover { background-color: #23262B; }
        """)
        self.setText(self.items[self.index])

    def setIndex(self, i, emit=True):
        i = i % len(self.items)
        if i != self.index:
            self.index = i
            self.setText(self.items[i])
            if emit:
                self.indexChanged.emit(i)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setIndex(self.index + 1)
            event.accept()
        elif event.button() == Qt.RightButton:
            self.setIndex(self.index - 1)
            event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()


class ModeSelector(QWidget):
    """Selector for STEREO / MID / SIDE."""
    modeChanged = pyqtSignal(int)
    LABELS = ["STEREO", "MID", "SIDE"]
    COLORS = ["#F59E0B", "#22C55E", "#EF4444"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode = 0
        self.setFixedSize(64, 96)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.PreventContextMenu)

    def setMode(self, m, emit=True):
        if m != self.mode:
            self.mode = m
            self.update()
            if emit:
                self.modeChanged.emit(m)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setMode(max(0, min(2, int(event.y() // 32))))
            event.accept()
        elif event.button() == Qt.RightButton:
            self.setMode(0)
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor("#181A1D"))
        painter.setPen(QPen(QColor("#4B5563"), 1))
        painter.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 4, 4)
        painter.setFont(QFont("Arial", 8, QFont.Bold))
        for i, label in enumerate(self.LABELS):
            row = QRectF(4, i * 32 + 3, self.width() - 8, 26)
            if i == self.mode:
                painter.setBrush(QColor(self.COLORS[i]))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(row, 3, 3)
                painter.setPen(QColor("#111214"))
            else:
                painter.setPen(QColor("#9CA3AF"))
            painter.drawText(row, Qt.AlignCenter, label)


class SoloButton(QWidget):
    """SOLO button for one band. Left-click toggles, right-click turns it off."""
    toggledSolo = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.on = False
        self.setFixedSize(46, 20)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.PreventContextMenu)

    def setOn(self, v, emit=True):
        v = bool(v)
        if v != self.on:
            self.on = v
            self.update()
            if emit:
                self.toggledSolo.emit(v)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setOn(not self.on)
            event.accept()
        elif event.button() == Qt.RightButton:
            self.setOn(False)
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if self.on:
            painter.setBrush(QColor("#F4D03F"))
            painter.setPen(QPen(QColor("#FDE68A"), 1))
            text_color = QColor("#111214")
        else:
            painter.setBrush(QColor("#181A1D"))
            painter.setPen(QPen(QColor("#4B5563"), 1))
            text_color = QColor("#9CA3AF")
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(text_color)
        painter.setFont(QFont("Arial", 8, QFont.Bold))
        painter.drawText(rect, Qt.AlignCenter, "SOLO")


class MainPanel(QWidget):
    """Main window: the panel with all controls, frames and crossover lines."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Triband UI - Three Band Compressor Control for Bitwig")
        self.knobs = {}
        self.cycles = {}
        self.mode = 0
        self.mode_state = {}
        self.solos = {}
        self._status_sent_modes = {}
        self.state_path = self.read_last_file()
        self.switches = {}
        self.status_switches = {}
        self.midi_out = None
        self.init_midi()
        self.init_meter_in()
        self.init_ui()
        self.setFixedSize(1120, self.layout().sizeHint().height())
        if self.load_state():
            self.send_all()
        QShortcut(QKeySequence("F5"), self, activated=self.send_all)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save_now)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, activated=self.save_as)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.open_file)
        self.update_title()

    def init_midi(self):
        try:
            self.midi_out = mido.open_output(PORT_NAME, virtual=True)
            print(f"Virtual MIDI port '{PORT_NAME}' created.")
        except Exception as e:
            print(f"Warning: could not create MIDI port ({e}). Running without MIDI.")
            return
        self.auto_connect()

    def init_meter_in(self):
        self.midi_in = None
        self.meter_target = [0.0, 0.0]
        self.meter_level = [0.0, 0.0]
        try:
            self.midi_in = mido.open_input(METER_IN_NAME, virtual=True)
        except Exception as e:
            print(f"Could not create meter input ({e}).")
            return
        try:
            out = subprocess.run(["aconnect", "-l"], capture_output=True, text=True).stdout
            src = dst = None
            current = None
            for line in out.splitlines():
                m = re.match(r"client (\d+): '([^']*)'", line)
                if m:
                    current = m.group(1)
                    if "Virtual Raw MIDI" in m.group(2) and src is None:
                        src = current
                elif re.search("'" + re.escape(METER_IN_NAME) + r"\s*'", line) and current is not None:
                    dst = current
            if src and dst:
                subprocess.run(["aconnect", f"{src}:0", f"{dst}:0"])
                print(f"Meter: connected {src}:0 to {dst}:0")
            else:
                print("Meter: nothing found to connect to.")
        except Exception as e:
            print(f"Could not connect the meter: {e}")
        self.meter_timer = QTimer(self)
        self.meter_timer.timeout.connect(self.poll_meter)
        self.meter_timer.start(30)

    def poll_meter(self):
        if not self.midi_in or not hasattr(self, "vu_left"):
            return
        for msg in self.midi_in.iter_pending():
            if msg.type == "control_change" and msg.channel == 15 and msg.control in (1, 2):
                self.meter_target[msg.control - 1] = msg.value / 127.0
        for i, vu in enumerate((self.vu_left, self.vu_right)):
            t = self.meter_target[i]
            lv = self.meter_level[i]
            lv += (t - lv) * (0.35 if t > lv else 0.12)
            self.meter_level[i] = lv
            vu.setLevel(lv)

    def auto_connect(self):
        """Connect our output port to the first 'Virtual Raw MIDI' device, if any."""
        try:
            out = subprocess.run(["aconnect", "-l"], capture_output=True, text=True).stdout
            src = dst = None
            current = None
            for line in out.splitlines():
                m = re.match(r"client (\d+): '([^']*)'", line)
                if m:
                    current = m.group(1)
                    if "Virtual Raw MIDI" in m.group(2) and dst is None:
                        dst = current
                elif re.search("'" + re.escape(PORT_NAME) + r"\s*'", line) and current is not None:
                    src = current
            if src and dst:
                subprocess.run(["aconnect", f"{src}:0", f"{dst}:0"])
                print(f"Connected {src}:0 to {dst}:0")
            else:
                print("No Virtual Raw MIDI device found to connect to.")
        except Exception as e:
            print(f"Could not connect automatically: {e}")

    def read_last_file(self):
        try:
            with open(LAST_FILE) as f:
                path = f.read().strip()
            if path and os.path.exists(path):
                return path
        except Exception:
            pass
        return STATE_FILE

    def remember_file(self):
        try:
            with open(LAST_FILE, "w") as f:
                f.write(self.state_path)
        except Exception as e:
            print(f"Could not remember last file: {e}")

    def update_title(self):
        if self.state_path == STATE_FILE:
            name = "Default"
        else:
            name = os.path.splitext(os.path.basename(self.state_path))[0]
        self.setWindowTitle("Triband UI - Three Band Compressor Control for Bitwig - " + name)
        if hasattr(self, "file_label"):
            self.file_label.setText("Preset: " + name)

    def save_now(self):
        if self.state_path == STATE_FILE:
            self.save_as()
            return
        self.save_state()
        self.file_label.setText("Saved ✓")
        QTimer.singleShot(1200, self.update_title)
        print("Saved:", self.state_path)

    def save_as(self):
        os.makedirs(PROJECT_DIR, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(self, "Save preset as", PROJECT_DIR,
                                              "Triband UI presets (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        self.state_path = path
        self.save_state()
        self.remember_file()
        self.update_title()
        print("Saved:", path)

    def open_file(self):
        os.makedirs(PROJECT_DIR, exist_ok=True)
        path, _ = QFileDialog.getOpenFileName(self, "Open preset", PROJECT_DIR,
                                              "Triband UI presets (*.json)")
        if not path:
            return
        self.save_state()
        old = self.state_path
        self.state_path = path
        self.mode_state = {}
        self._status_sent = {}
        self._status_sent_modes = {}
        self._mute_sent = {}
        if self.load_state():
            self.remember_file()
            self.update_title()
            print("Opened:", path, "- press F5 to send the values to Bitwig")
        else:
            self.state_path = old
            self.update_title()

    def cc_channel(self, cc_num):
        if cc_num in GLOBAL_CCS:
            return 0
        return self.mode

    def snapshot(self):
        return {
            "knobs": {k: w.value for k, w in self.knobs.items() if k not in GLOBAL_KNOBS},
            "switches": {k: bool(w.state) for k, w in self.switches.items()},
            "status": {k: w.state for k, w in self.status_switches.items()},
            "cycles": {k: w.index for k, w in self.cycles.items()},
            "solos": {k: bool(w.on) for k, w in self.solos.items()},
        }

    def fill_defaults(self, snap):
        """Give knobs missing from a saved snapshot their default value.

        Presets saved before a knob existed (e.g. the per-band INPUT) then load
        with that knob at its default instead of keeping the previous value.
        """
        knobs = snap.setdefault("knobs", {})
        for k, w in self.knobs.items():
            if k not in GLOBAL_KNOBS:
                knobs.setdefault(k, w.default_value)
        return snap

    def apply_snapshot(self, snap, include_globals=False):
        for k, v in snap.get("knobs", {}).items():
            if k in self.knobs and (include_globals or k not in GLOBAL_KNOBS):
                self.knobs[k].value = max(0, min(127, int(v)))
                self.knobs[k].update()
        for k, v in snap.get("switches", {}).items():
            if k in self.switches:
                self.switches[k].state = bool(v)
                self.switches[k].update()
        for k, v in snap.get("status", {}).items():
            if k in self.status_switches:
                self.status_switches[k].state = int(v)
                self.status_switches[k].update()
        for k, v in snap.get("cycles", {}).items():
            if k in self.cycles:
                self.cycles[k].setIndex(int(v), emit=False)
        for k, v in snap.get("solos", {}).items():
            if k in self.solos:
                self.solos[k].setOn(bool(v), emit=False)

    def set_mode(self, new):
        if new == self.mode:
            return
        old_snap = self.snapshot()
        self.mode_state[self.mode] = old_snap
        self._status_sent_modes[self.mode] = getattr(self, "_status_sent", {})
        snap = self.mode_state.pop(new, None)
        self.apply_snapshot(snap if snap is not None else old_snap)
        self._status_sent = self._status_sent_modes.get(new, {})
        self.mode = new
        self.mode_sel.setMode(new, emit=False)
        self.send_cc(CC_MAP["Mode"], MODE_VALUES[new], channel=0)
        print("Mode:", ["STEREO", "MID", "SIDE"][new])

    def save_state(self):
        states = dict(self.mode_state)
        states[self.mode] = self.snapshot()
        data = {
            "mode": self.mode,
            "globals": {
                "knobs": {k: self.knobs[k].value for k in GLOBAL_KNOBS if k in self.knobs},
            },
            "modes": {str(m): snap for m, snap in states.items()},
        }
        try:
            with open(self.state_path, "w") as f:
                json.dump(data, f, indent=1)
        except Exception as e:
            print(f"Could not save settings: {e}")

    def load_state(self):
        if not os.path.exists(self.state_path):
            return False
        try:
            with open(self.state_path) as f:
                data = json.load(f)
        except Exception as e:
            print(f"Could not read settings: {e}")
            return False
        if "modes" not in data:
            # Old format: everything belongs to STEREO
            self.apply_snapshot(self.fill_defaults(data), include_globals=True)
            return True
        modes = {int(m): self.fill_defaults(snap) for m, snap in data["modes"].items()}
        mode = int(data.get("mode", 0))
        if mode not in (0, 1, 2):
            mode = 0
        self.apply_snapshot(data.get("globals", {}), include_globals=True)
        self.apply_snapshot(modes.get(mode, {}))
        self.mode_state = {m: snap for m, snap in modes.items() if m != mode}
        self.mode = mode
        self.mode_sel.setMode(mode, emit=False)
        return True

    def send_snapshot(self, snap, ch):
        for k, v in snap.get("knobs", {}).items():
            if k in CC_MAP:
                self.send_cc(CC_MAP[k], v, channel=ch)
        for k, v in snap.get("switches", {}).items():
            if k in CC_MAP:
                self.send_cc(CC_MAP[k], 127 if v else 0, channel=ch)
        mutes = self.mode_mutes(ch)
        if not hasattr(self, "_mute_sent"):
            self._mute_sent = {}
        for prefix, st in snap.get("status", {}).items():
            self.send_cc(CC_MAP[f"{prefix} Mute"], mutes.get(prefix, 0), channel=ch)
            self._mute_sent[(ch, prefix)] = mutes.get(prefix, 0)
            self.send_cc(CC_MAP[f"{prefix} Byp"], 0 if st == 2 else 127, channel=ch)
        for k, v in snap.get("cycles", {}).items():
            if k in self.cycles and k in CC_MAP:
                n = len(self.cycles[k].items)
                self.send_cc(CC_MAP[k], int((v + 0.5) * 128 / n), channel=ch)

    def send_all(self):
        for k in GLOBAL_KNOBS:
            if k in self.knobs:
                self.send_cc(self.knobs[k].cc_num, self.knobs[k].value, channel=0)
        for m in (0, 1, 2):
            snap = self.snapshot() if m == self.mode else self.mode_state.get(m)
            if snap is not None:
                self.send_snapshot(snap, m)
        self._status_sent = {
            p: 0 if w.state == 2 else 127
            for p, w in self.status_switches.items()
        }
        self.send_cc(CC_MAP["Mode"], MODE_VALUES[self.mode], channel=0)
        self.update_mutes()
        print("Sent all values.")

    def schedule_save(self):
        if not hasattr(self, "_save_timer"):
            self._save_timer = QTimer(self)
            self._save_timer.setSingleShot(True)
            self._save_timer.timeout.connect(self.save_state)
        self._save_timer.start(600)

    def send_cc(self, cc_num, value, channel=None):
        self.schedule_save()
        if self.midi_out and cc_num is not None:
            try:
                msg = mido.Message('control_change', channel=(self.cc_channel(cc_num) if channel is None else channel), control=cc_num, value=value)
                self.midi_out.send(msg)
            except Exception as e:
                print(f"MIDI error: {e}")

    def make_cycle(self, cc_key, items):
        btn = CycleButton(items)
        btn.setMinimumWidth(74)
        btn.indexChanged.connect(
            lambda i, k=cc_key, n=len(items): self.send_cc(CC_MAP[k], int((i + 0.5) * 128 / n)))
        self.cycles[cc_key] = btn
        return btn

    def mode_snap(self, m):
        if m == self.mode:
            return self.snapshot()
        return self.mode_state.get(m) or {}

    def mode_mutes(self, m):
        group = (1, 2) if m in (1, 2) else (0,)
        snaps = {g: self.mode_snap(g) for g in group}
        solo_any = any(any(snaps[g].get("solos", {}).values()) for g in group)
        solos = snaps[m].get("solos", {})
        status = snaps[m].get("status", {})
        res = {}
        for prefix in self.status_switches:
            st = status.get(prefix, 1)
            muted = st == 0 or (solo_any and not solos.get(prefix, False))
            res[prefix] = 127 if muted else 0
        return res

    def update_mutes(self):
        if not hasattr(self, "_mute_sent"):
            self._mute_sent = {}
        group = (1, 2) if self.mode in (1, 2) else (0,)
        for m in group:
            for prefix, val in self.mode_mutes(m).items():
                if self._mute_sent.get((m, prefix)) != val:
                    self.send_cc(CC_MAP[f"{prefix} Mute"], val, channel=m)
                    self._mute_sent[(m, prefix)] = val

    def send_status(self, prefix, state):
        if not hasattr(self, "_status_sent"):
            self._status_sent = {}
        byp_val = 0 if state == 2 else 127
        if byp_val != self._status_sent.get(prefix):
            self.send_cc(CC_MAP[f"{prefix} Byp"], byp_val)
        self._status_sent[prefix] = byp_val
        self.update_mutes()

    def make_knob(self, label, sub="", size=52, is_grey=False, map_key=None):
        cc = CC_MAP[map_key] if map_key in CC_MAP else None
        knob = Knob(label, sub, size=size, is_grey=is_grey, cc_num=cc)
        if map_key:
            self.knobs[map_key] = knob
        if cc is not None:
            knob.valueChanged.connect(lambda val, c=cc: self.send_cc(c, val))
        return knob

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 12, 18, 16)
        main_layout.setSpacing(10)

        # --- TOP ROW ---
        top_layout = QHBoxLayout()
        top_layout.setSpacing(14)

        # 1. TRIBAND logo + INPUT
        left_top = QVBoxLayout()
        brand = QLabel("TRIBAND")
        brand.setStyleSheet("color: #F3F4F6; font-family: 'Arial Black', Arial; font-size: 24px; font-style: italic; letter-spacing: 2px;")
        left_top.addWidget(brand)

        input_box = self.create_section_box("INPUT")
        input_box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        in_knob = self.make_knob("GAIN", "(dB)", size=54, map_key="Input Gain")
        input_box.layout().addWidget(in_knob, alignment=Qt.AlignCenter)
        left_top.addWidget(input_box, alignment=Qt.AlignLeft)
        top_layout.addLayout(left_top)

        # 2. MODE (Stereo / Mid / Side)
        mode_box = self.create_section_box("MODE")
        mode_box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        self.mode_sel = ModeSelector()
        self.mode_sel.modeChanged.connect(self.set_mode)
        mode_box.layout().addWidget(self.mode_sel, alignment=Qt.AlignCenter)
        top_layout.addWidget(mode_box, alignment=Qt.AlignBottom)

        # 3. Preset name, file buttons and VU meters, centred between MODE and OUTPUT
        center_col = QVBoxLayout()
        center_col.setSpacing(6)
        center_col.addStretch()
        self.file_label = QLabel("")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: bold; background: transparent;")
        center_col.addWidget(self.file_label)
        btn_style = ("QPushButton { background-color: #181A1D; color: #D1D5DB; border: 1px solid #4B5563; "
                     "border-radius: 4px; font-size: 9px; font-weight: bold; } "
                     "QPushButton:hover { background-color: #23262B; }")
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()
        for text, slot in (("OPEN", self.open_file), ("SAVE", self.save_now), ("SAVE AS", self.save_as)):
            b = QPushButton(text)
            b.setFixedSize(104, 22)  # same width for all three, wide enough for "SAVE AS"
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet(btn_style)
            b.clicked.connect(slot)
            btn_row.addWidget(b)
        btn_row.addStretch()
        center_col.addLayout(btn_row)
        vu_layout = QHBoxLayout()
        vu_layout.setContentsMargins(0, 4, 0, 0)
        vu_layout.setSpacing(16)
        self.vu_left = VUMeter("LEFT")
        self.vu_right = VUMeter("RIGHT")
        vu_layout.addWidget(self.vu_left)
        vu_layout.addWidget(self.vu_right)
        center_col.addLayout(vu_layout)
        top_layout.addStretch(1)
        top_layout.addLayout(center_col)
        top_layout.addStretch(1)

        # 4. Model label + OUTPUT (Mix & Gain)
        right_top = QVBoxLayout()
        model_lbl = QLabel("THREE BAND STEREO · M/S COMPRESSOR")
        model_lbl.setAlignment(Qt.AlignRight)
        model_lbl.setStyleSheet("color: #E5E7EB; font-family: Arial; font-size: 11px; font-weight: bold;")
        right_top.addWidget(model_lbl)
        right_top.addStretch()

        out_box = self.create_section_box("OUTPUT")
        out_row = QHBoxLayout()
        mix_knob = self.make_knob("MIX", "WET / DRY", size=50, map_key="Mix")
        out_gain_knob = self.make_knob("GAIN", "(dB)", size=50, map_key="Output Gain")
        out_row.addWidget(mix_knob)
        out_row.addWidget(out_gain_knob)
        out_box.layout().addLayout(out_row)
        right_top.addWidget(out_box)
        top_layout.addLayout(right_top)

        main_layout.addLayout(top_layout)

        # --- BOTTOM ROW (LOW BAND | X-OVER | MID BAND | X-OVER | HIGH BAND) ---
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)

        # LOW BAND
        low_band = self.low_band = self.create_band_section(
            title="LOW BAND",
            switch_label="BIG",
            thresh_key="Lo Threshold",
            att_key="Lo Attack",
            rel_key="Lo Release",
            gain_key="Lo Gain"
        )
        bottom_layout.addWidget(low_band)

        # LOW X-OVER
        lo_xover_col = QVBoxLayout()
        lo_xover_knob = self.lo_xover_knob = self.make_knob("LOW X-OVER", "FREQ (Hz)", size=56, is_grey=True, map_key="Lo Freq")
        lo_xover_col.addWidget(lo_xover_knob, alignment=Qt.AlignTop | Qt.AlignHCenter)
        lo_xover_col.addStretch()
        bottom_layout.addLayout(lo_xover_col)

        # MID BAND
        mid_band = self.mid_band = self.create_band_section(
            title="MID BAND",
            switch_label=None,
            thresh_key="Mid Threshold",
            att_key="Mid Attack",
            rel_key="Mid Release",
            gain_key="Mid Gain"
        )
        bottom_layout.addWidget(mid_band)

        # HIGH X-OVER
        hi_xover_col = QVBoxLayout()
        hi_xover_knob = self.hi_xover_knob = self.make_knob("HIGH X-OVER", "FREQ (Hz)", size=56, is_grey=True, map_key="Hi Freq")
        hi_xover_col.addWidget(hi_xover_knob, alignment=Qt.AlignTop | Qt.AlignHCenter)
        hi_xover_col.addStretch()
        bottom_layout.addLayout(hi_xover_col)

        # HIGH BAND
        high_band = self.high_band = self.create_band_section(
            title="HIGH BAND",
            switch_label="AIR",
            thresh_key="Hi Threshold",
            att_key="Hi Attack",
            rel_key="Hi Release",
            gain_key="Hi Gain"
        )
        bottom_layout.addWidget(high_band)

        main_layout.addLayout(bottom_layout)

    def create_section_box(self, title):
        box = QFrame()
        box.setStyleSheet("""
            QFrame {
                border: 1px solid #6B7280;
                border-radius: 6px;
                background-color: rgba(255, 255, 255, 0.02);
            }
        """)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(8, 4, 8, 6)
        lbl = QLabel(title)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("border: none; color: #F3F4F6; font-weight: bold; font-size: 10px; background: transparent;")
        lay.addWidget(lbl)
        return box

    def create_band_section(self, title, switch_label, thresh_key, att_key, rel_key, gain_key):
        box = QFrame()
        box.setFixedWidth(285)
        box.setStyleSheet("""
            QFrame {
                border: 1.5px solid #9CA3AF;
                border-radius: 8px;
                background-color: rgba(20, 22, 25, 0.45);
            }
        """)
        layout = QVBoxLayout(box)
        layout.setContentsMargins(10, 6, 10, 8)
        layout.setSpacing(4)

        # Band title
        header = QLabel(title)
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("border: none; color: #FFFFFF; font-weight: bold; font-size: 11px; letter-spacing: 1px; background: transparent;")
        layout.addWidget(header)

        # Upper row: BIG/AIR switch + large THRESHOLD + SOLO/STATUS
        upper_row = QHBoxLayout()
        if switch_label:
            sw_col = QVBoxLayout()
            sw_lbl = QLabel(switch_label)
            sw_lbl.setAlignment(Qt.AlignCenter)
            sw_lbl.setStyleSheet("border: none; color: #D1D5DB; font-size: 8px; font-weight: bold; background: transparent;")
            sw_col.addWidget(sw_lbl)
            sw = ToggleSwitch("OFF", "ON", "#22C55E")
            sw.toggled.connect(lambda on, c=CC_MAP[switch_label]: self.send_cc(c, 127 if on else 0))
            self.switches[switch_label] = sw
            sw_col.addWidget(sw)
            upper_row.addLayout(sw_col)
        else:
            upper_row.addSpacing(46)

        thresh_knob = self.make_knob("THRESHOLD (dB)", "", size=64, map_key=thresh_key)
        upper_row.addWidget(thresh_knob, alignment=Qt.AlignCenter)

        status_col = QVBoxLayout()
        st_lbl = QLabel("STATUS")
        st_lbl.setAlignment(Qt.AlignCenter)
        st_lbl.setStyleSheet("border: none; color: #D1D5DB; font-size: 8px; font-weight: bold; background: transparent;")
        solo_btn = SoloButton()
        solo_btn.toggledSolo.connect(lambda on: self.update_mutes())
        self.solos[gain_key.split()[0]] = solo_btn
        status_col.addWidget(solo_btn, alignment=Qt.AlignHCenter)
        status_col.addWidget(st_lbl)
        status_sw = StatusSwitch()
        status_sw.stateChanged.connect(lambda st, pf=gain_key.split()[0]: self.send_status(pf, st))
        self.status_switches[gain_key.split()[0]] = status_sw
        status_col.addWidget(status_sw)
        upper_row.addLayout(status_col)

        layout.addLayout(upper_row)

        # VCA COLOR + INPUT + MAKE-UP
        out_row = QHBoxLayout()
        out_row.setSpacing(6)
        bnd = gain_key.split()[0]
        vca_col = QVBoxLayout()
        vca_col.setSpacing(1)
        vca_lbl = QLabel("VCA COLOR")
        vca_lbl.setFixedHeight(16)  # same height as the label area at the top of a Knob
        vca_lbl.setAlignment(Qt.AlignCenter)
        vca_lbl.setStyleSheet("border: none; color: #D1D5DB; font-size: 8px; font-weight: bold; background: transparent;")
        vca_col.addWidget(vca_lbl)
        vca_col.addWidget(self.make_cycle(f"{bnd} VCA", ["Clear", "Prism", "Transistor", "Saturate"]))
        vca_col.addStretch()
        out_row.addStretch()
        out_row.addLayout(vca_col)
        out_row.addSpacing(14)
        out_row.addWidget(self.make_knob("INPUT", "(dB)", size=26, map_key=f"{bnd} Input"), alignment=Qt.AlignTop)
        out_row.addWidget(self.make_knob("MAKE-UP", "(dB)", size=26, map_key=f"{bnd} Makeup"), alignment=Qt.AlignTop)
        out_row.addStretch()
        layout.addLayout(out_row)

        # Lower row: ATTACK, RELEASE, GAIN
        lower_row = QHBoxLayout()
        lower_row.setSpacing(2)
        att_knob = self.make_knob("ATTACK", "(mS)", size=44, map_key=att_key)
        rel_knob = self.make_knob("RELEASE", "(Sec)", size=44, map_key=rel_key)
        gain_knob = self.make_knob("GAIN", "(dB)", size=44, map_key=gain_key)

        lower_row.addWidget(att_knob)
        lower_row.addWidget(rel_knob)
        lower_row.addWidget(gain_knob)
        layout.addLayout(lower_row)

        # Additional Compressor+ controls
        prefix = gain_key.split()[0]
        extra_row = QHBoxLayout()
        extra_row.setSpacing(2)
        for name, text in (("Ratio", "RATIO"), ("Knee", "KNEE"), ("Relax", "RELAX"), ("Auto Timing", "AUTO")):
            extra_row.addWidget(self.make_knob(text, "", size=26, map_key=f"{prefix} {name}"))
        layout.addLayout(extra_row)

        sel_row = QHBoxLayout()
        sel_row.setSpacing(6)
        band = gain_key.split()[0]
        for title, key, items in (
            ("CHARACTER", f"{band} Character", ["Vanilla", "Smooth", "Over", "Glue", "Resist", "Smash"]),
            ("GR MODE", f"{band} GR Mode", ["Standard", "Beyond", "Dual"]),
        ):
            col = QVBoxLayout()
            col.setSpacing(1)
            lbl = QLabel(title)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("border: none; color: #D1D5DB; font-size: 8px; font-weight: bold; background: transparent;")
            col.addWidget(lbl)
            col.addWidget(self.make_cycle(key, items))
            sel_row.addLayout(col)
        layout.addLayout(sel_row)

        return box

    def paintEvent(self, event):
        """Paint the dark grey chassis and the white X lines between the bands."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Dark grey metal background
        bg_grad = QLinearGradient(0, 0, 0, self.height())
        bg_grad.setColorAt(0.0, QColor("#26292E"))
        bg_grad.setColorAt(0.5, QColor("#1E2024"))
        bg_grad.setColorAt(1.0, QColor("#17191C"))
        painter.fillRect(self.rect(), bg_grad)

        # Thin white X lines at the crossovers
        pen = QPen(QColor("#D1D5DB"), 2.0)
        painter.setPen(pen)

        # One X in the gap between each pair of bands, below the crossover knob
        for left, right, knob in ((self.low_band, self.mid_band, self.lo_xover_knob),
                                  (self.mid_band, self.high_band, self.hi_xover_knob)):
            cx = (left.geometry().right() + right.geometry().left()) / 2
            top = knob.geometry().bottom() + 17
            bottom = min(top + 150, left.geometry().bottom() - 20)
            painter.drawLine(QPointF(cx - 30, top), QPointF(cx + 30, bottom))
            painter.drawLine(QPointF(cx + 30, top), QPointF(cx - 30, bottom))

    def closeEvent(self, event):
        self.save_state()
        if self.midi_out:
            self.midi_out.close()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setDesktopFileName("triband-ui")
    app.setWindowIcon(QIcon.fromTheme("triband-ui"))
    window = MainPanel()
    window.show()
    sys.exit(app.exec_())
