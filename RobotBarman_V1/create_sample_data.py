"""
Sample data generator for testing Robot Barman GUI.
Run this to populate test data without going through setup.
"""

import os
import json
from datetime import datetime
from pathlib import Path
import config
from data.data_manager import DataManager
from data.models import Point, Bottle, Drink, Ingredient


def create_sample_data():
    """Create sample data for testing."""
    dm = DataManager()

    # Create session directory
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    session_dir = os.path.join(config.SETUPS_DIR, f"{timestamp}_sample_setup")
    Path(session_dir).mkdir(parents=True, exist_ok=True)

    print(f"Creating sample data in: {session_dir}")

    # Sample points
    points = [
        Point("Point 1", [0.0, 0.0, 0.0, 0.0, 0.0, 0.0], True),
        Point("Point 2", [10.5, 20.3, 15.2, 5.1, 30.0, 0.0], True),
        Point("Point 3", [25.0, 15.0, 10.5, 45.0, 20.0, 0.0], True),
        Point("Point 4", None, False),
        Point("Point 5", None, False),
    ]

    # Sample bottles
    bottles = [
        Bottle(1, "Vodka Bottle", "Vodka", 500),
        Bottle(2, "Lime Juice Bottle", "Lime Juice", 250),
        Bottle(3, "Cola Bottle", "Cola", 1000),
        Bottle(4, "Rum Bottle", "Rum", 500),
        Bottle(5, "Tonic Bottle", "Tonic Water", 750),
    ]

    # Sample drinks
    drinks = [
        Drink(1, "Vodka Lime", [
            Ingredient(1, "Vodka Bottle", 2),
            Ingredient(2, "Lime Juice Bottle", 1),
        ]),
        Drink(2, "Cuba Libre", [
            Ingredient(4, "Rum Bottle", 1),
            Ingredient(3, "Cola Bottle", 2),
        ]),
        Drink(3, "Gin & Tonic", [
            Ingredient(5, "Tonic Bottle", 2),
        ]),
    ]

    # Save data
    dm.save_points(points, session_dir)
    dm.save_bottles(bottles, session_dir)
    dm.save_drinks(drinks, session_dir)
    dm._update_current_setup(session_dir)

    print("✓ Points saved")
    print("✓ Bottles saved")
    print("✓ Drinks saved")
    print("\nSample data created successfully!")
    print(f"Current setup: {session_dir}")


if __name__ == "__main__":
    create_sample_data()
