#!/usr/bin/env python3
"""
AWP Launcher - The front door to the AWP toolkit

Shows current AWP state, launches GUI tools, and controls the daemon.
Deliberately thin: it doesn't reimplement anything, just dispatches.

Usage:
    python3 awp_launcher.py
"""

import os
import re
import subprocess
import sys
import fcntl
from pathlib import Path

# Make ~/awp importable
sys.path.insert(0, str(Path.home() / "awp"))

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QGroupBox, QMessageBox, QInputDialog, QComboBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPalette, QColor

from core.constants import (
    AWP_DIR, AVAILABLE_PRESETS, SHM_ACTIVE_PRESET,
    RUNTIME_STATE_PATH, AWP_FALLBACK_ACCENT
)
from backends import BACKEND_NAMES
from core.printer import get_printer

_printer = get_printer()

# Paths
ROTATION_MODE_FILE = "/dev/shm/awp_rotation_mode"
ROTATE_FLAG = Path("/tmp/awp_rotate")
ROTATE_PID_FILE = Path("/tmp/awp_rotate.pid")
DAEMON_PATH = str(AWP_DIR / "daemon.py")
DAEMON_LIGHT_PATH = str(AWP_DIR / "daemon-light.py")


# =============================================================================
# STATE HELPERS
# =============================================================================

def get_active_preset() -> str:
    """Read the active preset from /dev/shm."""
    try:
        with open(SHM_ACTIVE_PRESET) as f:
            return f.read().strip() or "(none)"
    except FileNotFoundError:
        return "(none)"


def get_rotation_mode() -> str:
    """Read the rotation mode file (light/full/on-demand)."""
    try:
        with open(ROTATION_MODE_FILE) as f:
            return f.read().strip()
    except FileNotFoundError:
        return "unknown"


def get_daemon_status() -> tuple:
    """Return (running, pid, kind) for the AWP daemon."""
    for kind, path in (("light", DAEMON_LIGHT_PATH), ("full", DAEMON_PATH)):
        result = subprocess.run(
            ["pgrep", "-f", path],
            capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip():
            pid = result.stdout.strip().split("\n")[0]
            return True, pid, kind
    return False, "", ""


def get_rotation_state() -> bool:
    """
    True if wallpaper auto-rotation is actually running.

    Two cases:
      - Qtile bypass: awp_rotate.sh's flag + live PID
      - Non-Qtile: full daemon is running (light daemon = no rotation)
    """
    if ROTATE_FLAG.exists() and ROTATE_PID_FILE.exists():
        try:
            pid = int(ROTATE_PID_FILE.read_text().strip())
            os.kill(pid, 0)
            return True
        except (ValueError, OSError, ProcessLookupError):
            return False

    running, _pid, kind = get_daemon_status()
    if running and kind == "full":
        return True
    return False


def get_current_de() -> str:
    """Detect the current desktop environment from the active preset's INI."""
    preset = get_active_preset()
    if preset == "(none)":
        return "unknown"

    ini_path = AWP_DIR / "presets" / preset / f"{preset}.ini"
    if not ini_path.exists():
        return "unknown"

    try:
        import configparser
        cfg = configparser.ConfigParser()
        cfg.read(ini_path)
        return cfg.get("general", "os_detected", fallback="unknown")
    except Exception:
        return "unknown"


def get_accent() -> str:
    """Read the accent color from /dev/shm runtime state."""
    try:
        import json
        with open(RUNTIME_STATE_PATH) as f:
            state = json.load(f)
        color = state.get("icon_color", "")
        if color.startswith("#") and len(color) == 7:
            return color
    except Exception:
        pass
    return AWP_FALLBACK_ACCENT


def _acquire_single_instance_lock(name: str) -> "object":
    """
    Acquire an exclusive lock to enforce single-instance behavior.

    Uses fcntl.flock on /dev/shm/awp_{name}.lock. The lock is
    kernel-managed: released automatically when the process exits
    (normally or on crash), so no stale-lock handling is needed.
    The lock file itself persists in /dev/shm (empty marker, 0 bytes).

    If another instance is already running, prints a message to stderr
    and attempts a desktop notification, then exits with code 0.

    Args:
        name: Tool name (e.g. "launcher").

    Returns:
        The open lock file object. Must be kept alive for the process
        lifetime, or the lock will be released.
    """
    lock_path = f"/dev/shm/awp_{name}.lock"
    lock_file = open(lock_path, "w")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (IOError, OSError):
        title = name.title()
        msg = f"{title} is already running."
        print(msg, file=sys.stderr)
        try:
            subprocess.run(
                ["notify-send", title, msg],
                timeout=2,
                check=False,
            )
        except Exception:
            pass
        sys.exit(0)
    return lock_file


# =============================================================================
# MAIN WINDOW
# =============================================================================

class AWPLauncher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AWP Launcher")
        self.setFixedSize(500, 850)
        self._tool_buttons = {}
        self._setup_ui()
        self._refresh_state()

        # Auto-refresh state every 3 seconds
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_state)
        self._timer.start(3000)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 15, 20, 15)

        # ─── Header ───
        header = QLabel(
            "<h1 style='color: #ddd; font-weight: 300; font-size: 26px;'>"
            "AWP Launcher</h1>"
        )
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        sub = QLabel("Front door to AWP tools and presets")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #888; font-size: 11px; margin-bottom: 5px;")
        layout.addWidget(sub)

        # ─── Status group ───
        status_group = QGroupBox(" Status ")
        status_group.setStyleSheet(self._group_style())
        status_layout = QVBoxLayout()
        status_layout.setSpacing(4)
        status_layout.setContentsMargins(15, 8, 15, 8)

        self.status_label = QLabel("…")
        self.preset_label = QLabel("…")
        self.de_label = QLabel("…")
        self.daemon_label = QLabel("…")
        self.rotation_label = QLabel("…")

        self.status_label.setToolTip("Current AWP status")
        self.preset_label.setToolTip("Currently active preset")
        self.de_label.setToolTip("Detected desktop environment")
        self.daemon_label.setToolTip("AWP daemon status")
        self.rotation_label.setToolTip("Wallpaper auto-rotation status")

        for lbl in (self.status_label, self.preset_label, self.de_label,
                    self.daemon_label, self.rotation_label):
            lbl.setStyleSheet("""
                QLabel {
                    color: #bbb;
                    font-size: 12px;
                }
            """)
            status_layout.addWidget(lbl)

        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        # ─── Control buttons ───
        control_row = QHBoxLayout()
        control_row.setSpacing(8)

        self.start_btn = QPushButton("Start AWP")
        self.start_btn.setFixedHeight(36)
        self.start_btn.clicked.connect(self._start_awp)
        self.start_btn.setStyleSheet(self._btn_style("#2d7d2d", "#3d9d3d"))
        self.start_btn.setToolTip("Activate AWP with the selected preset")

        self.stop_btn = QPushButton("Stop AWP")
        self.stop_btn.setFixedHeight(36)
        self.stop_btn.clicked.connect(self._stop_awp)
        self.stop_btn.setStyleSheet(self._btn_style("#5a2d2d", "#7a3d3d"))
        self.stop_btn.setToolTip("Stop the AWP daemon")

        self.rotate_btn = QPushButton("Auto-Rotate")
        self.rotate_btn.setFixedHeight(36)
        self.rotate_btn.clicked.connect(self._toggle_rotation)
        self.rotate_btn.setStyleSheet(self._rotate_btn_style(False))
        self.rotate_btn.setToolTip("Toggle wallpaper auto-rotation")

        control_row.addWidget(self.start_btn)
        control_row.addWidget(self.stop_btn)
        control_row.addWidget(self.rotate_btn)
        layout.addLayout(control_row)

        # Details row (below control buttons)
        details_row = QHBoxLayout()
        details_row.setSpacing(8)
        self.details_btn = QPushButton("Details")
        self.details_btn.setFixedHeight(26)
        self.details_btn.setStyleSheet(self._btn_style("#3a5a7a", "#4a7a9a"))
        self.details_btn.clicked.connect(self._show_start_details)
        self.details_btn.setToolTip(
            "Show the last AWP start output (for debugging)"
        )
        details_row.addWidget(self.details_btn)
        details_row.addStretch()
        layout.addLayout(details_row)

        # ─── Tools group ───
        tools_group = QGroupBox(" Tools ")
        tools_group.setStyleSheet(self._group_style())
        tools_layout = QVBoxLayout()
        tools_layout.setSpacing(6)
        tools_layout.setContentsMargins(15, 10, 15, 10)

        tools_layout.addWidget(self._make_tool_row(
            "Wini", "Create a new preset", "wini"))
        tools_layout.addWidget(self._make_tool_row(
            "Baker", "Bake themes for a preset", "baker"))
        tools_layout.addWidget(self._make_tool_row(
            "Bath", "Standalone theme manager", "bath"))
        tools_layout.addWidget(self._make_tool_row(
            "DAB", "Edit a preset's config", "dab"))

        tools_group.setLayout(tools_layout)
        layout.addWidget(tools_group)

        # ─── Preset Cloner group ───
        cloner_group = QGroupBox(" Preset Cloner ")
        cloner_group.setStyleSheet(self._group_style())
        cloner_layout = QVBoxLayout()
        cloner_layout.setContentsMargins(15, 8, 15, 8)
        cloner_layout.setSpacing(6)
        cloner_layout.addWidget(self._make_cloner_row())
        cloner_group.setLayout(cloner_layout)
        layout.addWidget(cloner_group)

        # ─── Supported DEs ───
        de_group = QGroupBox(" Supported Desktops ")
        de_group.setStyleSheet(self._group_style())
        de_layout = QVBoxLayout()
        de_layout.setContentsMargins(15, 8, 15, 8)
        de_layout.setSpacing(2)

        self.current_de_label = QLabel("Current: (unknown)")
        self.current_de_label.setStyleSheet("""
            QLabel {
                color: #bbb;
                font-size: 12px;
            }
        """)
        self.current_de_label.setToolTip("Currently active desktop environment")
        de_layout.addWidget(self.current_de_label)

        all_des = sorted(BACKEND_NAMES)
        de_text = " · ".join(all_des) if all_des else "(none detected)"
        self.available_de_label = QLabel(f"Available: {de_text}")
        self.available_de_label.setStyleSheet("""
            QLabel {
                color: #888;
                font-size: 11px;
            }
        """)
        self.available_de_label.setWordWrap(True)
        self.available_de_label.setMinimumHeight(40)
        self.available_de_label.setToolTip("All desktops supported by AWP backends")
        de_layout.addWidget(self.available_de_label)

        de_group.setLayout(de_layout)
        layout.addWidget(de_group)

        # ─── Quit ───
        quit_row = QHBoxLayout()
        quit_row.addStretch()
        self.quit_btn = QPushButton("Quit")
        self.quit_btn.setFixedSize(90, 32)
        self.quit_btn.clicked.connect(self.close)
        self.quit_btn.setStyleSheet("""
            QPushButton {
                font-weight: bold;
                font-size: 12px;
                background: #5a2d2d;
                color: #ddd;
                border: none;
                border-radius: 8px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background: #7a3d3d;
                color: white;
            }
            QPushButton:pressed {
                background: #4a1d1d;
            }
        """)
        self.quit_btn.setToolTip("Close the launcher (does not stop AWP)")
        quit_row.addWidget(self.quit_btn)
        layout.addLayout(quit_row)

    def _make_tool_row(self, name: str, desc: str, command: str) -> QWidget:
        """One row: tool name + description on the left, Launch button on the right."""
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(10)

        info = QVBoxLayout()
        info.setSpacing(0)
        name_lbl = QLabel(f"<b>{name}</b>")
        name_lbl.setStyleSheet("color: #ddd; font-size: 13px;")
        desc_lbl = QLabel(desc)
        desc_lbl.setStyleSheet("color: #888; font-size: 11px;")
        info.addWidget(name_lbl)
        info.addWidget(desc_lbl)
        rl.addLayout(info)
        rl.addStretch()

        btn = QPushButton("Launch")
        btn.setFixedSize(80, 28)
        btn.clicked.connect(lambda: self._launch_tool(command))
        btn.setStyleSheet(self._tool_btn_style(False))
        btn.setToolTip(f"Launch {name} — {desc}")
        rl.addWidget(btn)

        self._tool_buttons[command] = btn

        return row

    def _make_cloner_row(self) -> QWidget:
        """Cloner widget: label + Clone button on top, combos below, preview label."""
        row = QWidget()
        rl = QVBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(4)

        # Top: name + Clone button
        top = QHBoxLayout()
        top.setSpacing(6)
        name_lbl = QLabel("<b>Preset Cloner</b>")
        name_lbl.setStyleSheet("""
            QLabel {
                color: #ddd;
                font-size: 13px;
            }
        """)
        name_lbl.setToolTip("Clone a preset's config to other presets")
        top.addWidget(name_lbl)

        clone_btn = QPushButton("Clone")
        clone_btn.setFixedSize(80, 26)
        clone_btn.setStyleSheet(self._btn_style("#3a5a7a", "#4a7a9a"))
        clone_btn.clicked.connect(self._on_clone_clicked)
        clone_btn.setToolTip("Clone selected source preset to the selected target")
        top.addWidget(clone_btn)
        top.addStretch()
        rl.addLayout(top)

        # Source line
        src_row = QHBoxLayout()
        src_row.setSpacing(6)
        src_label = QLabel("Source:")
        src_label.setFixedWidth(50)
        src_label.setStyleSheet("""
            QLabel {
                color: #bbb;
                font-size: 11px;
            }
        """)
        src_label.setToolTip("Preset to clone from (source)")
        src_row.addWidget(src_label)

        self._cloner_src_combo = QComboBox()
        self._cloner_src_combo.setFixedWidth(210)
        self._cloner_src_combo.setFixedHeight(26)
        self._cloner_src_combo.setToolTip("Choose the preset to clone from")
        src_row.addWidget(self._cloner_src_combo)
        src_row.addStretch()
        rl.addLayout(src_row)

        # Target line
        tgt_row = QHBoxLayout()
        tgt_row.setSpacing(6)
        tgt_label = QLabel("Target:")
        tgt_label.setFixedWidth(50)
        tgt_label.setStyleSheet("""
            QLabel {
                color: #bbb;
                font-size: 11px;
            }
        """)
        tgt_label.setToolTip("Preset(s) to clone to (target)")
        tgt_row.addWidget(tgt_label)

        self._cloner_tgt_combo = QComboBox()
        self._cloner_tgt_combo.setFixedWidth(210)
        self._cloner_tgt_combo.setFixedHeight(26)
        self._cloner_tgt_combo.setToolTip(
            "Choose the preset (or all valid targets) to clone to"
        )
        self._cloner_tgt_combo.currentIndexChanged.connect(
            self._update_cloner_preview
        )
        tgt_row.addWidget(self._cloner_tgt_combo)
        tgt_row.addStretch()
        rl.addLayout(tgt_row)

        # Preview label (fixed height to avoid layout jump)
        self._cloner_preview_label = QLabel()
        self._cloner_preview_label.setStyleSheet(f"""
            QLabel {{
                color: {get_accent()};
                font-size: 11px;
                font-style: italic;
            }}
        """)
        self._cloner_preview_label.setWordWrap(True)
        self._cloner_preview_label.setFixedHeight(40)  # 2 lines at 10px + padding
        self._cloner_preview_label.setToolTip("These presets will be overwritten")
        preview_row = QHBoxLayout()
        preview_row.addSpacing(56)
        preview_row.addWidget(self._cloner_preview_label)
        preview_row.addStretch()
        rl.addLayout(preview_row)

        # Populate combos
        self._populate_cloner_combos()

        return row

    def _populate_cloner_combos(self):
        """Populate source + target combos based on available presets."""
        active = get_active_preset()
        presets = [
            name for name in sorted(AVAILABLE_PRESETS)
            if (AWP_DIR / "presets" / name / f"{name}.ini").exists()
        ]

        self._cloner_src_combo.blockSignals(True)
        self._cloner_src_combo.clear()
        for p in presets:
            label = f"{p} ✓" if p == active else p
            self._cloner_src_combo.addItem(label, p)
        if active in presets:
            self._cloner_src_combo.setCurrentIndex(presets.index(active))
        self._cloner_src_combo.blockSignals(False)

        try:
            self._cloner_src_combo.currentIndexChanged.disconnect(
                self._rebuild_cloner_targets
            )
        except TypeError:
            pass
        self._cloner_src_combo.currentIndexChanged.connect(
            self._rebuild_cloner_targets
        )

        self._rebuild_cloner_targets()

    def _rebuild_cloner_targets(self):
        """Rebuild target combo based on current source (skip source and active)."""
        src = self._cloner_src_combo.currentData()
        active = get_active_preset()
        presets = [
            name for name in sorted(AVAILABLE_PRESETS)
            if (AWP_DIR / "presets" / name / f"{name}.ini").exists()
        ]

        self._cloner_tgt_combo.blockSignals(True)
        self._cloner_tgt_combo.clear()
        self._cloner_tgt_combo.addItem("(All valid targets)", None)
        for p in presets:
            if p == src or p == active:
                continue
            self._cloner_tgt_combo.addItem(p, p)
        self._cloner_tgt_combo.blockSignals(False)

        self._update_cloner_preview()

    def _update_cloner_preview(self):
        """Update the preview label to show what will be overwritten."""
        if not hasattr(self, '_cloner_preview_label'):
            return

        src = self._cloner_src_combo.currentData()
        tgt = self._cloner_tgt_combo.currentData()

        if not src:
            self._cloner_preview_label.setText("")
            return

        active = get_active_preset()
        presets = [
            name for name in sorted(AVAILABLE_PRESETS)
            if (AWP_DIR / "presets" / name / f"{name}.ini").exists()
        ]

        if tgt is None:
            to_overwrite = [p for p in presets if p != src and p != active]
        else:
            to_overwrite = [tgt]

        if not to_overwrite:
            self._cloner_preview_label.setText("No valid targets")
        elif len(to_overwrite) == 1:
            self._cloner_preview_label.setText(f"Will overwrite: {to_overwrite[0]}")
        else:
            names = ", ".join(to_overwrite)
            self._cloner_preview_label.setText(
                f"Will overwrite {len(to_overwrite)} presets: {names}"
            )

    def _on_clone_clicked(self):
        """Handle Clone button: confirm and run preset_cloner.sh."""
        src = self._cloner_src_combo.currentData()
        tgt = self._cloner_tgt_combo.currentData()

        if not src:
            return

        active = get_active_preset()

        if tgt is None:
            to_overwrite = [
                p for p in sorted(AVAILABLE_PRESETS)
                if (AWP_DIR / "presets" / p / f"{p}.ini").exists()
                and p != src and p != active
            ]
            tgt_label = "all valid targets"
        else:
            to_overwrite = [tgt]
            tgt_label = tgt

        if not to_overwrite:
            QMessageBox.information(
                self, "Nothing to Clone",
                "No valid targets. Nothing to do."
            )
            return

        confirm_msg = (
            f"Clone: {src} → {tgt_label}\n\n"
            f"This will OVERWRITE {len(to_overwrite)} preset(s):\n"
        )
        for p in to_overwrite:
            confirm_msg += f"  • {p}\n"
        confirm_msg += "\nContinue?"

        reply = QMessageBox.question(
            self, "Confirm Clone", confirm_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        cmd = [str(AWP_DIR / "preset_cloner.sh"), "--source", src, "--yes"]
        if tgt is not None:
            cmd.extend(["--target", tgt])

        _printer.info(f"Launching cloner: {' '.join(cmd)}", backend="launcher")
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def _start_awp(self):
        preset = get_active_preset()

        if preset == "(none)":
            if not AVAILABLE_PRESETS:
                QMessageBox.warning(self, "No Presets",
                    "No presets found. Create one with Wini first.")
                return
            preset, ok = QInputDialog.getItem(
                self, "Select Preset", "Which preset to activate?",
                AVAILABLE_PRESETS, 0, False
            )
            if not ok:
                return

        awp_start = AWP_DIR / "awp_start.sh"
        if not awp_start.exists():
            QMessageBox.critical(self, "Error",
                f"awp_start.sh not found at {awp_start}")
            return

        _printer.info(f"Starting AWP with preset: {preset}", backend="launcher")

        # Log the output to /dev/shm/awp_start.log
        log_path = "/dev/shm/awp_start.log"
        try:
            with open(log_path, "w") as log:
                subprocess.Popen(
                    [str(awp_start), preset],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
        except Exception as e:
            QMessageBox.critical(self, "Error",
                f"Failed to launch awp_start.sh: {e}")
            return

        QTimer.singleShot(2000, self._refresh_state)

    def _show_start_details(self):
        """Show the last awp_start.sh output in a scrollable dialog."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton

        log_path = Path("/dev/shm/awp_start.log")
        if not log_path.exists():
            QMessageBox.information(
                self, "No Details",
                "No start log found.\n\n"
                "Click 'Start AWP' first to generate a log."
            )
            return

        try:
            content = log_path.read_text()
        except Exception as e:
            QMessageBox.critical(
                self, "Error",
                f"Failed to read log: {e}"
            )
            return

        if not content.strip():
            QMessageBox.information(
                self, "Empty Log",
                "The start log is empty.\n\n"
                "This can happen if awp_start.sh exited immediately."
            )
            return

        # Strip ANSI escape sequences (color codes, cursor movement, etc.)
        clean = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', content)

        # Strip any remaining control characters (keep \n and \t)
        clean = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', clean)

        dialog = QDialog(self)
        dialog.setWindowTitle("AWP Start Details")
        dialog.setMinimumSize(600, 500)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        text = QTextEdit()
        text.setPlainText(clean)
        text.setReadOnly(True)
        text.setStyleSheet("""
            QTextEdit {
                background: #1e1e1e;
                color: #ddd;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 8px;
                font-family: "Source Code Pro", monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(text)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setFixedSize(80, 28)
        close_btn.setStyleSheet(self._btn_style("#4a4a4a", "#5a5a5a"))
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        dialog.exec()    
    
    def _stop_awp(self):
        reply = QMessageBox.question(
            self, "Stop AWP",
            "Stop the AWP daemon?\n\nWallpapers will stop rotating and "
            "themes will stop switching on workspace change.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        _printer.info("Stopping AWP daemon", backend="launcher")
        subprocess.run(["pkill", "-f", DAEMON_PATH], check=False)
        subprocess.run(["pkill", "-f", DAEMON_LIGHT_PATH], check=False)

        QTimer.singleShot(1000, self._refresh_state)

    def _toggle_rotation(self):
        awp_rotate = AWP_DIR / "awp_rotate.sh"
        if not awp_rotate.exists():
            QMessageBox.critical(self, "Error",
                f"awp_rotate.sh not found at {awp_rotate}")
            return

        _printer.info("Toggling auto-rotation", backend="launcher")
        subprocess.Popen(
            [str(awp_rotate)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        QTimer.singleShot(2000, self._refresh_state)

    def _launch_tool(self, command: str):
        """Launch a tool by command name (PATH first, then ~/awp/<name>.py)."""
        import shutil
        if shutil.which(command):
            _printer.info(f"Launching {command} from PATH", backend="launcher")
            subprocess.Popen([command])
            return

        local_path = AWP_DIR / f"{command}.py"
        if local_path.exists():
            _printer.info(f"Launching {local_path}", backend="launcher")
            subprocess.Popen(["python3", str(local_path)])
            return

        QMessageBox.critical(
            self, "Error",
            f"Tool not found on PATH or at {local_path}"
        )

    def _is_tool_running(self, command: str) -> bool:
        """Check if a tool is already running (via pgrep)."""
        patterns = [
            f"/{command}$",
            f"/{command}\\.py$",
        ]
        for pattern in patterns:
            result = subprocess.run(
                ["pgrep", "-f", pattern],
                capture_output=True, text=True
            )
            if result.returncode == 0 and result.stdout.strip():
                return True
        return False

    def _refresh_state(self):
        """Update all status labels based on current system state."""
        preset = get_active_preset()
        running, pid, kind = get_daemon_status()
        rotation_on = get_rotation_state()
        de = get_current_de()
        accent = get_accent()
        bypassed = de.startswith("qtile_")
        active = (preset != "(none)") and (running or bypassed)

        # Status
        if running:
            self.status_label.setText(
                "Status: <span style='color: #4d9d4d;'>● Running</span>"
            )
        elif bypassed:
            self.status_label.setText(
                "Status: <span style='color: #4d9d4d;'>● Running (Qtile bypass)</span>"
            )
        else:
            self.status_label.setText(
                "Status: <span style='color: #888;'>○ Not running</span>"
            )

        # Preset
        self.preset_label.setText(
            f"Preset: <span style='color:{accent};'>{preset}</span>"
        )

        # Desktop
        if de in BACKEND_NAMES:
            self.de_label.setText(
                f"Desktop: <span style='color:{accent};'>{de}</span>"
            )
        else:
            self.de_label.setText(
                f"Desktop: <span style='color:#d04040;'>{de}</span>"
            )

        # Daemon
        if running:
            self.daemon_label.setText(f"Daemon: PID {pid} ({kind})")
        elif bypassed:
            self.daemon_label.setText("Daemon: bypass (Qtile handles ws switches)")
        else:
            self.daemon_label.setText("Daemon: not running")

        # Auto-rotate
        if rotation_on:
            self.rotation_label.setText(
                "Auto-rotate: <span style='color: #4d9d4d;'>● ON</span>"
            )
        else:
            self.rotation_label.setText(
                "Auto-rotate: <span style='color: #888;'>○ OFF</span>"
            )

        # DE display
        self.current_de_label.setText(
            f"Current: <span style='color:{accent}; font-weight:bold;'>{de}</span>"
        )

        # Start AWP: enabled if not active, OR if bypassed (Qtile — can re-run awp_start.sh)
        # Actually — always enabled if the preset is known OR if picker would appear.
        # Simpler: enabled unless a daemon is running (XFCE/Cinnamon: no daemon = not started)
        self.start_btn.setEnabled(not running)

        # Stop AWP: enabled only if a daemon is running
        self.stop_btn.setEnabled(running)

        # Auto-Rotate: enabled if active (preset is set, regardless of daemon)
        self.rotate_btn.setEnabled(active)
        self._set_rotate_btn_style(rotation_on)

        # Tool buttons
        for command, btn in self._tool_buttons.items():
            is_running = self._is_tool_running(command)
            btn.setEnabled(not is_running)
            btn.setStyleSheet(self._tool_btn_style(is_running))
            if is_running:
                btn.setText("Running")
                btn.setToolTip(f"{command.title()} is running")
            else:
                btn.setText("Launch")
                btn.setToolTip(f"Launch {command.title()}")

    def _set_rotate_btn_style(self, is_on: bool):
        """Update the rotate button's visual state based on rotation status."""
        self.rotate_btn.setStyleSheet(self._rotate_btn_style(is_on))
        if is_on:
            self.rotate_btn.setToolTip("Auto-rotate is ON — click to turn off")
        else:
            self.rotate_btn.setToolTip("Auto-rotate is OFF — click to turn on")

    # ─── Styles ───

    def _group_style(self) -> str:
        return """
            QGroupBox {
                color: #ccc;
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #555;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 6px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
            }
        """

    def _btn_style(self, bg: str, hover: str) -> str:
        return f"""
            QPushButton {{
                font-weight: bold;
                font-size: 12px;
                background: {bg};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
            }}
            QPushButton:hover {{
                background: {hover};
            }}
            QPushButton:disabled {{
                background: #333;
                color: #666;
            }}
        """

    def _rotate_btn_style(self, is_on: bool) -> str:
        if is_on:
            return """
                QPushButton {
                    font-weight: bold;
                    font-size: 12px;
                    background: #6a3d8a;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background: #8a5daa;
                }
                QPushButton:disabled {
                    background: #333;
                    color: #666;
                }
            """
        else:
            return """
                QPushButton {
                    font-weight: bold;
                    font-size: 12px;
                    background: #4a4a4a;
                    color: #bbb;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background: #5a5a5a;
                }
                QPushButton:disabled {
                    background: #333;
                    color: #666;
                }
            """

    def _tool_btn_style(self, is_running: bool) -> str:
        if is_running:
            return """
                QPushButton {
                    font-weight: bold;
                    font-size: 12px;
                    background: #2d7d2d;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:disabled {
                    background: #2d7d2d;
                    color: #cfc;
                }
            """
        else:
            return """
                QPushButton {
                    font-weight: bold;
                    font-size: 12px;
                    background: #3a5a7a;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background: #4a7a9a;
                }
            """


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    lock = _acquire_single_instance_lock("launcher")

    app = QApplication(sys.argv)

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(42, 42, 42))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(221, 221, 221))
    palette.setColor(QPalette.ColorRole.Base, QColor(60, 60, 60))
    palette.setColor(QPalette.ColorRole.Text, QColor(221, 221, 221))
    palette.setColor(QPalette.ColorRole.Button, QColor(68, 68, 68))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(221, 221, 221))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)

    # Tooltip style — accent-colored, borderless (matches other AWP tools)
    accent = get_accent()
    app.setStyleSheet(f"""
        QToolTip {{
            background-color: {accent};
            color: #ffffff;
            border: none;
            padding: 6px 4px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: bold;
        }}
    """)

    window = AWPLauncher()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
