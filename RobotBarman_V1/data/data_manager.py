"""
Data Manager for handling CSV and JSON file operations.
"""

import os
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import config
from data.models import Point, Bottle, Drink, Ingredient


class DataManager:
    """Manages data persistence for points, bottles, and drinks."""

    def __init__(self):
        """Initialize data manager and ensure directories exist."""
        self._ensure_directories()

    @staticmethod
    def _ensure_directories():
        """Ensure required directories exist."""
        Path(config.DATA_DIR).mkdir(parents=True, exist_ok=True)
        Path(config.SETUPS_DIR).mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _create_session_dir() -> str:
        """Create a new timestamped session directory."""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        session_dir = os.path.join(config.SETUPS_DIR, f"{timestamp}_setup")
        Path(session_dir).mkdir(parents=True, exist_ok=True)
        return session_dir

    @staticmethod
    def _update_current_setup(session_dir: str):
        """Update current_setup.txt with the latest setup directory."""
        with open(config.CURRENT_SETUP_FILE, 'w') as f:
            f.write(session_dir)

    # Points Operations
    def save_points(self, points: List[Point], session_dir: str):
        """Save points to CSV and JSON files."""
        # Save to CSV
        csv_path = os.path.join(session_dir, "points.csv")
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["point_name", "joint1", "joint2", "joint3", "joint4", "joint5", "joint6"])
            for point in points:
                if point.recorded and point.joints:
                    row = [point.name] + point.joints
                else:
                    row = [point.name] + [""] * config.JOINTS_PER_POINT
                writer.writerow(row)

        # Save to JSON
        json_path = os.path.join(session_dir, "points.json")
        data = {
            "setup_timestamp": os.path.basename(session_dir).replace("_setup", ""),
            "points": [point.to_dict() for point in points]
        }
        with open(json_path, 'w') as f:
            json.dump(data, f, indent=2)

    def load_points(self, session_dir: str) -> List[Point]:
        """Load points from JSON file."""
        json_path = os.path.join(session_dir, "points.json")
        if not os.path.exists(json_path):
            # Return default empty points
            return [Point(name=f"Point {i+1}") for i in range(config.MAX_POINTS)]

        with open(json_path, 'r') as f:
            data = json.load(f)
        return [Point.from_dict(p) for p in data.get("points", [])]

    # Bottles Operations
    def save_bottles(self, bottles: List[Bottle], session_dir: str):
        """Save bottles to CSV and JSON files."""
        # Save to CSV
        csv_path = os.path.join(session_dir, "bottles.csv")
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["bottle_id", "bottle_name", "content_type", "initial_volume_ml", "slot"])
            for bottle in bottles:
                writer.writerow([bottle.id, bottle.name, bottle.content, bottle.initial_volume_ml, bottle.slot])

        # Save to JSON
        json_path = os.path.join(session_dir, "bottles.json")
        data = {
            "setup_timestamp": os.path.basename(session_dir).replace("_setup", ""),
            "bottles": [bottle.to_dict() for bottle in bottles]
        }
        with open(json_path, 'w') as f:
            json.dump(data, f, indent=2)

    def load_bottles(self, session_dir: str) -> List[Bottle]:
        """Load bottles from JSON file."""
        json_path = os.path.join(session_dir, "bottles.json")
        if not os.path.exists(json_path):
            return []

        with open(json_path, 'r') as f:
            data = json.load(f)
        return [Bottle.from_dict(b) for b in data.get("bottles", [])]

    # Drinks Operations
    def save_drinks(self, drinks: List[Drink], session_dir: str):
        """Save drinks to CSV and JSON files."""
        # Save to CSV
        csv_path = os.path.join(session_dir, "drinks.csv")
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                "drink_id", "drink_name",
                "bottle_id_1", "shots_1",
                "bottle_id_2", "shots_2",
                "bottle_id_3", "shots_3"
            ])
            for drink in drinks:
                row = [drink.id, drink.name]
                for i in range(3):
                    if i < len(drink.ingredients):
                        ing = drink.ingredients[i]
                        row.extend([ing.bottle_id, ing.shots])
                    else:
                        row.extend(["", ""])
                writer.writerow(row)

        # Save to JSON
        json_path = os.path.join(session_dir, "drinks.json")
        data = {
            "setup_timestamp": os.path.basename(session_dir).replace("_setup", ""),
            "drinks": [drink.to_dict() for drink in drinks]
        }
        with open(json_path, 'w') as f:
            json.dump(data, f, indent=2)

    def load_drinks(self, session_dir: str) -> List[Drink]:
        """Load drinks from JSON file."""
        json_path = os.path.join(session_dir, "drinks.json")
        if not os.path.exists(json_path):
            return []

        with open(json_path, 'r') as f:
            data = json.load(f)
        return [Drink.from_dict(d) for d in data.get("drinks", [])]

    # Session Management
    def load_latest_setup(self) -> Optional[str]:
        """Load path to most recent setup directory."""
        if not os.path.exists(config.CURRENT_SETUP_FILE):
            return None

        with open(config.CURRENT_SETUP_FILE, 'r') as f:
            path = f.read().strip()

        if os.path.exists(path):
            return path
        return None

    def create_new_session(self) -> str:
        """Create a new session and return its directory path."""
        session_dir = self._create_session_dir()
        self._update_current_setup(session_dir)
        return session_dir

    def save_session(self, points: List[Point], bottles: List[Bottle],
                     drinks: List[Drink], session_dir: str) -> str:
        """Save all session data and update current setup."""
        self.save_points(points, session_dir)
        self.save_bottles(bottles, session_dir)
        self.save_drinks(drinks, session_dir)
        self._update_current_setup(session_dir)
        return session_dir
