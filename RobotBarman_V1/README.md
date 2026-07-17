# Robot Barman GUI

A Python-based desktop application that controls a Dobot collaborative robot arm to create mixed drinks. The application features a complete setup workflow and an interactive drink ordering system.

## Features

- **Setup Mode**: Configure robot control points, bottles, and drink recipes
- **Demo Mode**: Order drinks with visual progress tracking
- **Data Persistence**: All configurations saved in CSV and JSON formats
- **Modern UI**: Clean, intuitive PyQt5 interface with visual feedback
- **Session Management**: Automatic timestamped setup sessions

## System Requirements

- **Python**: 3.8 or higher
- **Operating System**: macOS, Windows, or Linux
- **RAM**: Minimum 2GB
- **Screen Resolution**: Minimum 800x600

## Installation

### 1. Clone or Download the Repository

```bash
cd robot_barman
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

Or manually:

```bash
pip install PyQt5==5.15.7
```

### 3. Create the Data Directory

The application will automatically create the data directory, but you can pre-create it:

```bash
mkdir -p ~/robot_barman_data
```

## Project Structure

```
robot_barman/
├── main.py                      # Application entry point
├── config.py                    # Configuration and constants
├── requirements.txt             # Python dependencies
├── README.md                    # This file
│
├── ui/                          # User interface modules
│   ├── __init__.py
│   ├── main_window.py          # Main application window
│   ├── welcome_dialog.py       # Welcome/login screen
│   ├── setup_pages.py          # Pages 1, 2, 3 of setup
│   └── demo_page.py            # Demo mode interface
│
├── data/                        # Data handling modules
│   ├── __init__.py
│   ├── models.py               # Data classes (Point, Bottle, Drink)
│   └── data_manager.py         # CSV/JSON I/O operations
│
└── logic/                       # Business logic modules
    ├── __init__.py
    └── setup_controller.py     # Setup workflow controller
```

## Running the Application

### From Command Line

```bash
python main.py
```

Or on macOS/Linux:

```bash
python3 main.py
```

The application window will open with a welcome screen presenting two options: Setup and Demo.

## Usage Guide

### Welcome Screen

- **Setup**: Click to configure the robot and create drink recipes
  - Requires password: `barman123`
- **Demo**: Click to order drinks using a previously saved configuration

### Setup Mode

Setup consists of 3 configuration pages:

#### Page 1: Robot Control

Configure robot arm points and control modes:

- **Drag Mode Toggle**: Enable/disable gravity compensation
  - OFF (Red) | ON (Green)
- **Gripper Control**: Open or close the robot's gripper
  - CLOSED (Red) | OPEN (Green)
- **Record Points**: Capture and store 5 predefined robot positions
  - Click "Record Selected Point" to save current joint angles
  - Points turn green when recorded
  - Click "Reset Selected Point" or "Reset All Points" to clear

**Navigation**:
- Click "Next →" to proceed to Page 2
- Recorded points are saved automatically

#### Page 2: Bottles Configuration

Add and manage liquid bottles for drink recipes:

- **Bottle Name**: Unique identifier (e.g., "Vodka Bottle")
- **Content Type**: The liquid (e.g., "Vodka", "Lime Juice")
- **Volume (ml)**: Initial liquid amount in milliliters
- **Constraints**: Maximum 8 bottles per setup

**Actions**:
- Fill in all three fields and click "Add Bottle"
- Select and click "Remove Selected Bottle" to delete
- Each bottle gets a unique ID for recipe references

**Navigation**:
- Click "Next →" to proceed to Page 3
- Click "← Previous" to go back to Page 1

#### Page 3: Drinks Configuration

Create custom drink recipes using configured bottles:

- **Drink Name**: Unique name for the recipe
- **Ingredients**: Select up to 3 bottles and specify shots for each
  - Maximum 3 bottles per drink
  - Maximum 2 shots per bottle
  - Leave as "None" for unused ingredients
- **Constraints**: Only ingredients with "None" as bottle are ignored

**Actions**:
- Enter drink name
- Select bottles and set shots (1 or 2)
- Click "Add Drink"
- Select and click "Remove Selected Drink" to delete existing recipes

**Finishing Setup**:
- Click "Finish" to save the entire configuration
- All data is stored as timestamped sessions with CSV and JSON backups
- Configuration becomes available in Demo mode

### Demo Mode

Order drinks using your saved configuration:

1. **Welcome Message**: "Buongiorno! Vuoi un drink?"

2. **Ordering Options**:

   **Option 1: Preset Drinks**
   - Select "Choose a preset drink"
   - Pick a drink from the dropdown
   - Click "VAI!" to order

   **Option 2: Custom Drink**
   - Select "Create your own drink"
   - Choose up to 3 bottles and set shots
   - Click "VAI!" to order

3. **Progress Tracking**:
   - A progress bar animates during preparation
   - Message displays: "Work in progress... Making [Drink Name]"
   - Completion: "✓ Drink ready! Enjoy! 🍹"

4. **Return to Welcome**:
   - Click "← Back" to return to the main welcome screen

## Data Storage

### Directory Structure

```
~/robot_barman_data/
├── setups/
│   └── 2024-01-15_14-35-22_setup/
│       ├── points.csv
│       ├── points.json
│       ├── bottles.csv
│       ├── bottles.json
│       ├── drinks.csv
│       └── drinks.json
└── current_setup.txt           # Path to most recent setup
```

### File Formats

#### points.json

```json
{
  "setup_timestamp": "2024-01-15_14-35-22",
  "points": [
    {
      "name": "Point 1",
      "joints": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "recorded": true
    },
    {
      "name": "Point 2",
      "joints": null,
      "recorded": false
    }
  ]
}
```

#### bottles.json

```json
{
  "setup_timestamp": "2024-01-15_14-35-22",
  "bottles": [
    {
      "id": 1,
      "name": "Vodka Bottle",
      "content": "Vodka",
      "initial_volume_ml": 500
    }
  ]
}
```

#### drinks.json

```json
{
  "setup_timestamp": "2024-01-15_14-35-22",
  "drinks": [
    {
      "id": 1,
      "name": "Vodka Lime",
      "ingredients": [
        {"bottle_id": 1, "bottle_name": "Vodka Bottle", "shots": 2},
        {"bottle_id": 2, "bottle_name": "Lime Juice", "shots": 1}
      ]
    }
  ]
}
```

CSV files are also maintained for spreadsheet compatibility.

## Configuration

Edit `config.py` to customize:

```python
# Data Directory
DATA_DIR = os.path.expanduser("~/robot_barman_data")

# Window Settings
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600

# Password
SETUP_PASSWORD = "barman123"

# Robot Constraints
MAX_BOTTLES = 8
MAX_BOTTLES_PER_DRINK = 3
MAX_SHOTS_PER_BOTTLE = 2

# Colors
COLOR_PRIMARY = "#2196F3"
COLOR_SUCCESS = "#4CAF50"
COLOR_DANGER = "#F44336"
```

## Keyboard Shortcuts

- **Esc**: Cancel dialog or return to welcome screen
- **Tab**: Navigate between input fields
- **Enter**: Confirm selection or submit form

## Password Reset

The default setup password is `barman123`. To change it, edit `config.py`:

```python
SETUP_PASSWORD = "your_new_password"
```

## Troubleshooting

### Application won't start

```bash
# Verify Python installation
python --version

# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

### Data not saving

- Check directory permissions: `ls -la ~/robot_barman_data/`
- Ensure write permissions: `chmod 755 ~/robot_barman_data/`

### PyQt5 import errors

```bash
# Reinstall PyQt5
pip uninstall PyQt5
pip install PyQt5==5.15.7
```

### Missing data on demo startup

- Verify a setup has been saved (you should see "Setup saved successfully!" message)
- Check that `current_setup.txt` contains a valid path

## Future Enhancements

- Real-time robot arm integration via Dobot API
- Bottle inventory tracking and volume depletion
- Recipe history and statistics
- Undo/redo functionality
- Multi-language support (English/Italian)
- Camera feedback for drink verification
- Voice feedback for completed orders

## Testing

To test the application without a connected robot:

1. Run Setup mode
2. On Page 1, click "Record Selected Point" to simulate point recording
3. On Page 2, add bottles (e.g., "Vodka", "Lime Juice", "Cola")
4. On Page 3, create recipes (e.g., "Vodka Lime", "Cuba Libre")
5. Click "Finish"
6. Switch to Demo mode and order drinks

The progress bar will animate, simulating drink preparation.

## File Format Specifications

### CSV Format

**points.csv**:
```csv
point_name,joint1,joint2,joint3,joint4,joint5,joint6
Point 1,0.0,0.0,0.0,0.0,0.0,0.0
Point 2,10.5,20.3,15.2,5.1,30.0,0.0
```

**bottles.csv**:
```csv
bottle_id,bottle_name,content_type,initial_volume_ml
1,Bottle 1,Vodka,500
2,Bottle 2,Lime Juice,250
```

**drinks.csv**:
```csv
drink_id,drink_name,bottle_id_1,shots_1,bottle_id_2,shots_2,bottle_id_3,shots_3
1,Vodka Lime,1,2,2,1,,,
```

## License

This project is provided as-is for educational and commercial use.

## Support

For issues, questions, or feature requests, please refer to the specification document included in the project.

---

**Version**: 1.0  
**Last Updated**: January 2024  
**Author**: Martina Anese
