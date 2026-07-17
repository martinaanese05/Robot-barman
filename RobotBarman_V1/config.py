"""
Configuration settings for Robot Barman GUI application.
"""

import os
import shutil
from pathlib import Path

# Data Directory  --------------------------------------------------------
# Setups are stored INSIDE the project (next to this file) so they travel
# with the project folder instead of living in the user's home directory.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_ROOT, "data_store")
SETUPS_DIR = os.path.join(DATA_DIR, "setups")
CURRENT_SETUP_FILE = os.path.join(DATA_DIR, "current_setup.txt")

# Where setups used to live (older versions). On first run we copy any
# existing setups from there into the project so they aren't "lost".
LEGACY_DATA_DIR = os.path.expanduser("~/robot_barman_data")
LEGACY_SETUPS_DIR = os.path.join(LEGACY_DATA_DIR, "setups")


def _migrate_legacy_data():
    """Copy setups from the old home-folder location into the project.

    Idempotent: only copies a setup if it isn't already present, so it's
    safe to run on every startup and never overwrites newer work.
    """
    try:
        os.makedirs(SETUPS_DIR, exist_ok=True)
        if os.path.isdir(LEGACY_SETUPS_DIR) and os.path.abspath(LEGACY_SETUPS_DIR) != os.path.abspath(SETUPS_DIR):
            for name in os.listdir(LEGACY_SETUPS_DIR):
                src = os.path.join(LEGACY_SETUPS_DIR, name)
                dst = os.path.join(SETUPS_DIR, name)
                if os.path.isdir(src) and not os.path.exists(dst):
                    shutil.copytree(src, dst)
        # bring the "current setup" pointer over if we don't have one yet
        legacy_cur = os.path.join(LEGACY_DATA_DIR, "current_setup.txt")
        if os.path.exists(legacy_cur) and not os.path.exists(CURRENT_SETUP_FILE):
            shutil.copy2(legacy_cur, CURRENT_SETUP_FILE)
    except Exception as e:
        print(f"[CONFIG] Legacy data migration skipped: {e}")


_migrate_legacy_data()

# Window Settings
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
WINDOW_TITLE = "Robot Barman GUI"

# Password
SETUP_PASSWORD = "barman123"

# Robot Constraints
MAX_POINTS = 21  # 1 home + 5 glass + 5 fill + 5 mix + 5 serve/return

JOINTS_PER_POINT = 6
MAX_BOTTLES = 8
MAX_BOTTLES_PER_DRINK = 3
MAX_SHOTS_PER_BOTTLE = 2
SHOT_SIZE_ML = 30  # FEATURE #2: Each shot is 30ml

# Movement timing (seconds) - configurable from the web Setup page.
# These control how long the arm pauses around each point-to-point move.
MOVE_WAIT_TIME = 2.0   # time waited for each move to reach/settle at a point
MOVE_PAUSE = 0.3       # extra pause AFTER reaching a point (the gap between moves)
DISPENSE_PAUSE = 0.5   # pause held at the bottle while liquid flows

# UI Styling
BUTTON_HEIGHT = 40
BUTTON_WIDTH = 100
INPUT_HEIGHT = 35

# Colors
COLOR_PRIMARY = "#2196F3"
COLOR_SUCCESS = "#4CAF50"
COLOR_DANGER = "#F44336"
COLOR_WARNING = "#FF9800"
COLOR_DISABLED = "#CCCCCC"
COLOR_RECORDED = "#4CAF50"
COLOR_UNRECORDED = "#999999"

# FEATURE #4: Screen preferences
PREFERRED_SCREEN = 0  # 0 = primary, 1 = secondary, etc.
REMEMBER_WINDOW_POSITION = True
SAVE_GEOMETRY = None

# Dobot CR5 Robot Configuration
DOBOT_IP = "192.168.201.1"  # Robot IP address
DOBOT_PORT = 29999  # Robot communication port
DOBOT_SPEED = 50  # Default speed (1-100%)
