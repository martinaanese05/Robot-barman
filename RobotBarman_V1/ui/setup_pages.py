"""
Setup pages for Robot Barman GUI configuration.
"""

import time
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QSpinBox, QDoubleSpinBox, QListWidget, QListWidgetItem, QComboBox,
    QMessageBox, QFrame, QDialog, QTextEdit
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor
import config
from logic.setup_controller import SetupController
from data.models import Ingredient

# Import Dobot robot control
try:
    from robot.dobot_cr5 import DobotRobot
    DOBOT_AVAILABLE = True
except ImportError:
    DOBOT_AVAILABLE = False


class SetupPage1(QWidget):
    """Page 1: Robot Control - Drag Mode, Gripper, Points Management."""

    def __init__(self, controller: SetupController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.drag_mode_on = False
        self.gripper_open = False
        self.robot = None  # Dobot robot instance
        self.in_drag_mode = False
        self.robot_status_label = None  # Will be created in init_ui
        self.init_ui()
        # Initialize robot AFTER UI is created
        self._init_robot()

    def _init_robot(self):
        """Initialize Dobot robot connection."""
        if DOBOT_AVAILABLE:
            try:
                self.robot = DobotRobot(ip=config.DOBOT_IP if hasattr(config, 'DOBOT_IP') else "192.168.201.1")
                self.controller.robot = self.robot  # Store in controller for access from other pages
                if self.robot.connect():
                    self.robot_status_label.setText("🟢 Robot Connected")
                    self.robot_status_label.setStyleSheet("color: green; font-weight: bold;")
                else:
                    self.robot_status_label.setText("🔴 Robot Offline")
                    self.robot_status_label.setStyleSheet("color: red; font-weight: bold;")
            except Exception as e:
                self.robot_status_label.setText(f"🔴 Error: {str(e)[:30]}")
                self.robot_status_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.robot_status_label.setText("⚠️ Dobot SDK Not Installed")
            self.robot_status_label.setStyleSheet("color: orange; font-weight: bold;")

    def init_ui(self):
        """Initialize UI elements."""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Page 1: Robot Control")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        # Robot Status Section
        status_frame = QFrame()
        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("Robot Status:"))
        self.robot_status_label = QLabel("⚠️ Initializing...")
        self.robot_status_label.setStyleSheet("color: orange; font-weight: bold;")
        status_layout.addWidget(self.robot_status_label)
        status_layout.addStretch()
        status_frame.setLayout(status_layout)
        layout.addWidget(status_frame)

        # Drag Mode Section (Real Robot)
        drag_frame = QFrame()
        drag_layout = QVBoxLayout()
        
        drag_title = QLabel("🤖 Dobot Drag Mode (Real Robot):")
        drag_title_font = QFont()
        drag_title_font.setBold(True)
        drag_title.setFont(drag_title_font)
        drag_layout.addWidget(drag_title)
        
        drag_buttons_layout = QHBoxLayout()
        
        self.enter_drag_btn = QPushButton("Enter Drag Mode")
        self.enter_drag_btn.setStyleSheet(f"background-color: {config.COLOR_PRIMARY}; color: white;")
        self.enter_drag_btn.clicked.connect(self._enter_drag_mode)
        drag_buttons_layout.addWidget(self.enter_drag_btn)
        
        self.record_drag_btn = QPushButton("Record Point (in Drag Mode)")
        self.record_drag_btn.setStyleSheet(f"background-color: {config.COLOR_SUCCESS}; color: white;")
        self.record_drag_btn.setEnabled(False)
        self.record_drag_btn.clicked.connect(self._record_point_drag)
        drag_buttons_layout.addWidget(self.record_drag_btn)
        
        self.exit_drag_btn = QPushButton("Exit Drag Mode")
        self.exit_drag_btn.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white;")
        self.exit_drag_btn.setEnabled(False)
        self.exit_drag_btn.clicked.connect(self._exit_drag_mode)
        drag_buttons_layout.addWidget(self.exit_drag_btn)
        
        drag_layout.addLayout(drag_buttons_layout)
        drag_frame.setLayout(drag_layout)
        layout.addWidget(drag_frame)

        # Gripper Section
        gripper_frame = QFrame()
        gripper_layout = QHBoxLayout()
        gripper_label = QLabel("Gripper:")
        
        # Grip Init Button
        self.grip_init_btn = QPushButton("Grip Init")
        self.grip_init_btn.setFixedWidth(100)
        self.grip_init_btn.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold;")
        self.grip_init_btn.clicked.connect(self._init_gripper)
        
        # Gripper Toggle Button
        self.gripper_btn = QPushButton("CLOSED")
        self.gripper_btn.setFixedWidth(100)
        self.gripper_btn.clicked.connect(self._toggle_gripper)
        self._update_button_color(self.gripper_btn, self.gripper_open)
        
        gripper_layout.addWidget(gripper_label)
        gripper_layout.addWidget(self.grip_init_btn)
        gripper_layout.addWidget(self.gripper_btn)
        gripper_layout.addStretch()
        gripper_frame.setLayout(gripper_layout)
        layout.addWidget(gripper_frame)

        # Points Management
        points_label = QLabel("Record Robot Points:")
        points_font = QFont()
        points_font.setBold(True)
        points_label.setFont(points_font)
        layout.addWidget(points_label)

        self.points_list = QListWidget()
        self._refresh_points_list()
        layout.addWidget(self.points_list)

        # Points buttons
        points_btn_layout = QHBoxLayout()

        record_btn = QPushButton("Record Selected Point")
        record_btn.clicked.connect(self._record_point)
        points_btn_layout.addWidget(record_btn)

        reset_btn = QPushButton("Reset Selected Point")
        reset_btn.clicked.connect(self._reset_point)
        points_btn_layout.addWidget(reset_btn)

        reset_all_btn = QPushButton("Reset All Points")
        reset_all_btn.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white;")
        reset_all_btn.clicked.connect(self._reset_all_points)
        points_btn_layout.addWidget(reset_all_btn)

        layout.addLayout(points_btn_layout)

        # Test Points Button
        test_btn_layout = QHBoxLayout()
        self.test_btn = QPushButton("▶️ Test Recorded Points")
        self.test_btn.setStyleSheet(f"background-color: #FF9800; color: white; font-weight: bold;")
        self.test_btn.clicked.connect(self._test_points)
        test_btn_layout.addWidget(self.test_btn)
        test_btn_layout.addStretch()
        layout.addLayout(test_btn_layout)
        
        layout.addStretch()
        self.setLayout(layout)

    def _toggle_drag_mode(self):
        """Toggle drag mode on/off."""
        self.drag_mode_on = not self.drag_mode_on
        self.drag_mode_btn.setText("ON" if self.drag_mode_on else "OFF")
        self._update_button_color(self.drag_mode_btn, self.drag_mode_on)

    def _run_script(self, script_name: str) -> bool:
        """Run a gripper script on the robot via socket.
        
        Args:
            script_name: Name of the script to run (e.g., "gripper_open")
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import socket
            
            # Try to connect, with retry logic
            max_retries = 3
            retry_delay = 1.0
            
            for attempt in range(max_retries):
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5)
                    sock.connect((config.DOBOT_IP, config.DOBOT_PORT))
                    
                    command = f"RunScript({script_name})"
                    print(f"[GRIPPER] Sending: {command}")
                    sock.sendall((command + "\n").encode())
                    time.sleep(0.5)
                    
                    try:
                        response = sock.recv(1024)
                        print(f"[GRIPPER] Response: {response.decode().strip()}")
                    except socket.timeout:
                        print("[GRIPPER] No response (timeout)")
                    
                    # Properly close socket
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except:
                        pass
                    sock.close()
                    time.sleep(0.5)  # Wait for port to be released
                    
                    return True
                    
                except socket.error as e:
                    print(f"[GRIPPER] Socket error (attempt {attempt+1}/{max_retries}): {e}")
                    try:
                        sock.close()
                    except:
                        pass
                    
                    if attempt < max_retries - 1:
                        print(f"[GRIPPER] Retrying in {retry_delay} seconds...")
                        time.sleep(retry_delay)
                    else:
                        print(f"[GRIPPER] Failed after {max_retries} attempts")
                        return False
            
            return False
            
        except Exception as e:
            print(f"[GRIPPER] Error: {e}")
            return False

    def _init_gripper(self):
        """Initialize the gripper."""
        try:
            self.grip_init_btn.setEnabled(False)
            self.grip_init_btn.setText("Initializing...")
            
            print("\n[GRIPPER] === Initializing Gripper ===")
            
            # Clear any errors and enable robot
            from dobot_api import DobotApiDashboard
            print("[GRIPPER] Connecting to robot...")
            dashboard = DobotApiDashboard(config.DOBOT_IP, config.DOBOT_PORT)
            
            print("[GRIPPER] Clearing errors...")
            print(dashboard.ClearError())
            time.sleep(0.5)
            
            print("[GRIPPER] Enabling robot...")
            print(dashboard.EnableRobot())
            time.sleep(1)
            
            # Close dashboard connection BEFORE opening socket
            print("[GRIPPER] Closing dashboard connection...")
            dashboard.close()
            time.sleep(1.5)  # Wait for port to be fully released
            
            # Run gripper init script
            print("[GRIPPER] Running gripper_init script...")
            success = self._run_script("gripper_init")
            
            if success:
                print("[GRIPPER] ✓ Gripper initialized!")
                QMessageBox.information(self, "Success", "✓ Gripper initialized successfully!")
                self.gripper_open = False
                self.gripper_btn.setText("CLOSED")
                self._update_button_color(self.gripper_btn, False)
            else:
                print("[GRIPPER] ✗ Failed to initialize gripper")
                QMessageBox.warning(self, "Error", "Failed to initialize gripper!\nCheck robot connection.")
        
        except Exception as e:
            print(f"[GRIPPER] Exception: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "Error", f"Error initializing gripper:\n{str(e)}")
        
        finally:
            self.grip_init_btn.setEnabled(True)
            self.grip_init_btn.setText("Grip Init")

    def _toggle_gripper(self):
        """Toggle gripper open/close with real robot control."""
        try:
            if not self.gripper_open:
                # Open gripper
                print("\n[GRIPPER] === Opening Gripper ===")
                self.gripper_btn.setEnabled(False)
                self.gripper_btn.setText("Opening...")
                
                success = self._run_script("gripper_open")
                
                if success:
                    print("[GRIPPER] ✓ Gripper opened!")
                    self.gripper_open = True
                    self.gripper_btn.setText("OPEN")
                    self._update_button_color(self.gripper_btn, True)
                else:
                    print("[GRIPPER] ✗ Failed to open gripper")
                    QMessageBox.warning(self, "Error", "Failed to open gripper!")
                    self.gripper_btn.setText("CLOSED")
            else:
                # Close gripper
                print("\n[GRIPPER] === Closing Gripper ===")
                self.gripper_btn.setEnabled(False)
                self.gripper_btn.setText("Closing...")
                
                success = self._run_script("gripper_close")
                
                if success:
                    print("[GRIPPER] ✓ Gripper closed!")
                    self.gripper_open = False
                    self.gripper_btn.setText("CLOSED")
                    self._update_button_color(self.gripper_btn, False)
                else:
                    print("[GRIPPER] ✗ Failed to close gripper")
                    QMessageBox.warning(self, "Error", "Failed to close gripper!")
                    self.gripper_btn.setText("OPEN")
        
        except Exception as e:
            print(f"[GRIPPER] Exception: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "Error", f"Error toggling gripper:\n{str(e)}")
        
        finally:
            self.gripper_btn.setEnabled(True)

    def _record_point(self):
        """Record currently selected point (with real robot data or drag mode data)."""
        if self.points_list.currentItem() is None:
            QMessageBox.warning(self, "Error", "Please select a point to record!")
            return

        # Get the point name from stored data (not from text)
        item = self.points_list.currentItem()
        point_name = item.data(Qt.UserRole)  # Get the stored point name
        
        if point_name is None:
            # Item doesn't have data (might be a header) - try extracting from text
            item_text = item.text()
            point_name = item_text.strip().split(" - ")[0].strip()
        
        # Try to get real robot data
        if self.robot and self.robot.connected:
            angles = self.robot.get_angles()
            if angles is None:
                QMessageBox.warning(self, "Error", "Failed to read robot angles!")
                return
            
            # Validate we got 6 angles
            if len(angles) != 6:
                QMessageBox.warning(self, "Error", f"Expected 6 angles, got {len(angles)}")
                return
            
            joints = list(angles)  # Convert to list
            source = "from robot"
            
            # Record the point
            success = self.controller.record_point(point_name, joints)
            if not success:
                QMessageBox.warning(self, "Error", 
                    f"Failed to record {point_name}.\n"
                    f"Point name: '{point_name}' (check if this is correct)")
                return
            
            self._refresh_points_list()
            QMessageBox.information(self, "Success", 
                f"✓ {point_name} recorded {source}!\n"
                f"Angles: {[f'{a:.2f}°' for a in joints]}")
        else:
            QMessageBox.warning(self, "Error", 
                "Robot not connected!\n\n"
                "To record real positions:\n"
                "1. Enter Drag Mode first\n"
                "2. Manually move robot to desired position\n"
                "3. Select the point you want to record\n"
                "4. Click 'Record Selected Point'\n\n"
                "OR power on the robot and connect it.")

    def _reset_point(self):
        """Reset selected point."""
        if self.points_list.currentItem() is None:
            QMessageBox.warning(self, "Error", "Please select a point!")
            return

        # Get the point name from stored data (not from text)
        item = self.points_list.currentItem()
        point_name = item.data(Qt.UserRole)  # Get the stored point name
        
        if point_name is None:
            # Item doesn't have data (might be a header) - try extracting from text
            item_text = item.text()
            point_name = item_text.strip().split(" - ")[0].strip()
        
        self.controller.reset_point(point_name)
        self._refresh_points_list()

    def _reset_all_points(self):
        """Reset all points."""
        reply = QMessageBox.question(
            self, "Confirm",
            "Are you sure you want to reset all points?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.controller.reset_all_points()
            self._refresh_points_list()

    def _refresh_points_list(self):
        """Refresh the points list display with visual grouping."""
        self.points_list.clear()
        
        # Define groups for visual organization
        groups = {
            "🏠 HOME POSITION": ["Home Position"],
            "🥤 PICK UP GLASS (5 points)": ["Glass - Approach", "Glass - Grasp", "Glass - Lift", 
                                             "Glass - Move to Table", "Glass - Place Down"],
            "🛟 SAFE POINT": ["Safe Point"],
            "🍹 FILL THE GLASS (5 points)": ["Fill - Move to Bottles", "Fill - Bottle Position 1",
                                              "Fill - Bottle Position 2", "Fill - Bottle Position 3",
                                              "Fill - Return to Glass"],
            "🥄 MIX THE DRINK (5 points)": ["Mix - Approach Glass", "Mix - Insert Stick",
                                             "Mix - Stir Position 1", "Mix - Stir Position 2",
                                             "Mix - Remove Stick"],
            "🎁 GIVE DRINK & RETURN HOME (5 points)": ["Serve - Grasp Glass", "Serve - Move to Customer",
                                                        "Serve - Place Glass", "Return - Move to Home",
                                                        "Return - Home Position"],
        }
        
        # Add points grouped by workflow
        for group_name, point_names in groups.items():
            # Add group header
            header_item = QListWidgetItem(group_name)
            header_font = QFont()
            header_font.setBold(True)
            header_font.setPointSize(11)
            header_item.setFont(header_font)
            header_item.setForeground(QColor("#1976D2"))
            header_item.setFlags(header_item.flags() & ~Qt.ItemIsSelectable)  # Not selectable
            self.points_list.addItem(header_item)
            
            # Add points in this group
            for point_name in point_names:
                for point in self.controller.points:
                    if point.name == point_name:
                        status = "✓ Recorded" if point.recorded else "○ Not recorded"
                        item_text = f"  {point.name} - {status}"
                        item = QListWidgetItem(item_text)
                        # Store the actual point name as item data for easy retrieval
                        item.setData(Qt.UserRole, point.name)
                        color = QColor(config.COLOR_RECORDED) if point.recorded else QColor(config.COLOR_UNRECORDED)
                        item.setForeground(color)
                        self.points_list.addItem(item)
                        break

    @staticmethod
    def _update_button_color(button: QPushButton, is_on: bool):
        """Update button color based on state."""
        if is_on:
            button.setStyleSheet(f"background-color: {config.COLOR_SUCCESS}; color: white; font-weight: bold;")
        else:
            button.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white; font-weight: bold;")

    # Dobot Drag Mode Methods
    def _enter_drag_mode(self):
        """Enter drag mode on real robot."""
        if not self.robot or not self.robot.connected:
            QMessageBox.warning(self, "Error", "Robot not connected!")
            return
        
        reply = QMessageBox.question(
            self, "Enter Drag Mode",
            "⚠️ IMPORTANT:\n\n"
            "1. Make sure the robot arm is physically reachable\n"
            "2. Clear the workspace of obstacles\n"
            "3. Be ready to stop immediately if needed\n\n"
            "Enter drag mode?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.robot.enter_drag_mode():
                self.in_drag_mode = True
                self.enter_drag_btn.setEnabled(False)
                self.record_drag_btn.setEnabled(True)
                self.exit_drag_btn.setEnabled(True)
                QMessageBox.information(self, "Success", 
                    "✓ Robot is now in drag mode\n"
                    "You can manually move the robot arm.\n"
                    "Click 'Record Point' when ready to record a position.")
            else:
                QMessageBox.warning(self, "Error", "Failed to enter drag mode!")

    def _record_point_drag(self):
        """Record the currently selected point while in drag mode."""
        if not self.in_drag_mode or not self.robot:
            QMessageBox.warning(self, "Error", "Not in drag mode!\n\nClick 'Enter Drag Mode' first.")
            return
        
        if self.points_list.currentItem() is None:
            QMessageBox.warning(self, "Error", "Please select a point first!")
            return
        
        # Get the point name from stored data (not from text)
        item = self.points_list.currentItem()
        point_name = item.data(Qt.UserRole)  # Get the stored point name
        
        if point_name is None:
            # Item doesn't have data (might be a header) - try extracting from text
            item_text = item.text()
            point_name = item_text.strip().split(" - ")[0].strip()
        
        # Get current angles from robot
        angles = self.robot.get_angles()
        if angles is None:
            QMessageBox.warning(self, "Error", "Failed to read robot angles!")
            return
        
        # Validate we got 6 angles
        if len(angles) != 6:
            QMessageBox.warning(self, "Error", f"Expected 6 angles, got {len(angles)}")
            return
        
        joints = list(angles)  # Convert to list
        
        # Record the selected point
        success = self.controller.record_point(point_name, joints)
        if not success:
            QMessageBox.warning(self, "Error", 
                f"Failed to record {point_name}.\n"
                f"Point name: '{point_name}' (check if this is correct)")
            return
        
        self._refresh_points_list()
        
        QMessageBox.information(self, "Success", 
            f"✓ {point_name} recorded!\n"
            f"Angles: {[f'{a:.2f}°' for a in joints]}\n\n"
            f"Select another point to record more,\n"
            f"or click 'Exit Drag Mode' when done.")

    def _exit_drag_mode(self):
        """Exit drag mode on real robot."""
        if not self.robot:
            return
        
        if self.robot.exit_drag_mode():
            self.in_drag_mode = False
            self.enter_drag_btn.setEnabled(True)
            self.record_drag_btn.setEnabled(False)
            self.exit_drag_btn.setEnabled(False)
            QMessageBox.information(self, "Success", "✓ Exited drag mode")
        else:
            QMessageBox.warning(self, "Error", "Failed to exit drag mode!")

    def _test_points(self):
        """Test recorded points by moving to them."""
        if not self.robot or not self.robot.connected:
            QMessageBox.warning(self, "Error", "Robot not connected!")
            return
        
        recorded_points = [p for p in self.controller.points if p.recorded]
        if not recorded_points:
            QMessageBox.warning(self, "Error", "No points recorded yet!")
            return
        
        reply = QMessageBox.question(
            self, "Test Points",
            f"Test {len(recorded_points)} recorded points?\n\n"
            "Robot will move to each point in sequence.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            progress_dialog = QDialog(self)
            progress_dialog.setWindowTitle("Testing Points")
            progress_dialog.setGeometry(300, 300, 400, 200)
            progress_layout = QVBoxLayout()
            
            status_text = QTextEdit()
            status_text.setReadOnly(True)
            progress_layout.addWidget(status_text)
            progress_dialog.setLayout(progress_layout)
            progress_dialog.show()
            
            try:
                # Move to home first
                status_text.append("📍 Moving to HOME position...")
                if self.robot.home():
                    status_text.append("✓ Arrived at HOME\n")
                else:
                    status_text.append("❌ Failed to move home\n")
                
                # Test each recorded point
                for i, point in enumerate(recorded_points, 1):
                    status_text.append(f"📍 Moving to {point.name}...")
                    if self.robot.move_to_angles(point.joints, wait_time=4):
                        status_text.append(f"✓ Arrived at {point.name}\n")
                    else:
                        status_text.append(f"❌ Failed to move to {point.name}\n")
                
                # Return to home
                status_text.append("📍 Returning to HOME...")
                if self.robot.home():
                    status_text.append("✓ Returned to HOME")
                
                status_text.append("\n✓ Test complete!")
                
            except Exception as e:
                status_text.append(f"\n❌ Error: {e}")
            
            progress_dialog.show()


class SetupPage2(QWidget):
    """Page 2: Bottles Configuration."""

    def __init__(self, controller: SetupController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.init_ui()

    def init_ui(self):
        """Initialize UI elements."""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Page 2: Bottles Configuration")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        # Input section
        input_frame = QFrame()
        input_layout = QVBoxLayout()

        # Bottle name
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Bottle Name:"))
        self.bottle_name_input = QLineEdit()
        name_layout.addWidget(self.bottle_name_input)
        input_layout.addLayout(name_layout)

        # Content type
        content_layout = QHBoxLayout()
        content_layout.addWidget(QLabel("Content Type:"))
        self.bottle_content_input = QLineEdit()
        content_layout.addWidget(self.bottle_content_input)
        input_layout.addLayout(content_layout)

        # Volume
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume (ml):"))
        self.bottle_volume_input = QDoubleSpinBox()
        self.bottle_volume_input.setMaximum(10000)
        self.bottle_volume_input.setValue(500)
        volume_layout.addWidget(self.bottle_volume_input)
        input_layout.addStretch()
        input_layout.addLayout(volume_layout)

        input_frame.setLayout(input_layout)
        layout.addWidget(input_frame)

        # Add button
        add_btn = QPushButton("Add Bottle")
        add_btn.setFixedHeight(40)
        add_btn.setStyleSheet(f"background-color: {config.COLOR_SUCCESS}; color: white;")
        add_btn.clicked.connect(self._add_bottle)
        layout.addWidget(add_btn)

        # Bottles list
        list_label = QLabel("Configured Bottles:")
        list_font = QFont()
        list_font.setBold(True)
        list_label.setFont(list_font)
        layout.addWidget(list_label)

        self.bottles_list = QListWidget()
        self._refresh_bottles_list()
        layout.addWidget(self.bottles_list)

        # Remove button
        remove_btn = QPushButton("Remove Selected Bottle")
        remove_btn.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white;")
        remove_btn.clicked.connect(self._remove_bottle)
        layout.addWidget(remove_btn)

        layout.addStretch()
        self.setLayout(layout)

    def _add_bottle(self):
        """Add a new bottle."""
        name = self.bottle_name_input.text().strip()
        content = self.bottle_content_input.text().strip()
        volume = self.bottle_volume_input.value()

        if not name or not content:
            QMessageBox.warning(self, "Error", "Please fill in all fields!")
            return

        if not self.controller.can_add_bottle():
            QMessageBox.warning(self, "Error", f"Maximum {config.MAX_BOTTLES} bottles allowed!")
            return

        if self.controller.add_bottle(name, content, volume):
            self.bottle_name_input.clear()
            self.bottle_content_input.clear()
            self.bottle_volume_input.setValue(500)
            self._refresh_bottles_list()
            QMessageBox.information(self, "Success", "Bottle added!")
        else:
            QMessageBox.warning(self, "Error", "Could not add bottle (duplicate name or invalid values)!")

    def _remove_bottle(self):
        """Remove selected bottle."""
        if self.bottles_list.currentItem() is None:
            QMessageBox.warning(self, "Error", "Please select a bottle!")
            return

        item_text = self.bottles_list.currentItem().text()
        bottle_id = int(item_text.split()[1].strip("(ID:").rstrip(")"))
        self.controller.remove_bottle(bottle_id)
        self._refresh_bottles_list()

    def _refresh_bottles_list(self):
        """Refresh the bottles list display."""
        self.bottles_list.clear()
        for bottle in self.controller.bottles:
            # FEATURE #2: Show both initial and current volume
            item_text = f"{bottle.name} (ID: {bottle.id}) - {bottle.content} | Current: {bottle.current_volume_ml:.0f}ml (Init: {bottle.initial_volume_ml:.0f}ml)"
            self.bottles_list.addItem(item_text)


class SetupPage3(QWidget):
    """Page 3: Drinks Configuration."""

    def __init__(self, controller: SetupController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.ingredient_inputs = []
        self.init_ui()

    def init_ui(self):
        """Initialize UI elements."""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Page 3: Drinks Configuration")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        # Drink name
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Drink Name:"))
        self.drink_name_input = QLineEdit()
        name_layout.addWidget(self.drink_name_input)
        layout.addLayout(name_layout)

        # Ingredients section
        ing_label = QLabel("Ingredients (max 3):")
        ing_font = QFont()
        ing_font.setBold(True)
        ing_label.setFont(ing_font)
        layout.addWidget(ing_label)

        # Create ingredient input rows
        for i in range(config.MAX_BOTTLES_PER_DRINK):
            ing_layout = QHBoxLayout()
            ing_layout.addWidget(QLabel(f"Ingredient {i+1}:"))

            bottle_combo = QComboBox()
            bottle_combo.addItem("None", -1)
            self.ingredient_inputs.append({"combo": bottle_combo})
            ing_layout.addWidget(bottle_combo)

            shots_spin = QSpinBox()
            shots_spin.setMinimum(1)
            shots_spin.setMaximum(config.MAX_SHOTS_PER_BOTTLE)
            shots_spin.setValue(1)
            ing_layout.addWidget(QLabel("Shots:"))
            ing_layout.addWidget(shots_spin)
            self.ingredient_inputs[i]["shots"] = shots_spin

            ing_layout.addStretch()
            layout.addLayout(ing_layout)

        # Note: bottle combos will be refreshed in showEvent()

        # Add button
        add_drink_btn = QPushButton("Add Drink")
        add_drink_btn.setFixedHeight(40)
        add_drink_btn.setStyleSheet(f"background-color: {config.COLOR_SUCCESS}; color: white;")
        add_drink_btn.clicked.connect(self._add_drink)
        layout.addWidget(add_drink_btn)

        # Drinks list
        drinks_label = QLabel("Configured Drinks:")
        drinks_font = QFont()
        drinks_font.setBold(True)
        drinks_label.setFont(drinks_font)
        layout.addWidget(drinks_label)

        self.drinks_list = QListWidget()
        self._refresh_drinks_list()
        layout.addWidget(self.drinks_list)

        # Remove button
        remove_btn = QPushButton("Remove Selected Drink")
        remove_btn.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white;")
        remove_btn.clicked.connect(self._remove_drink)
        layout.addWidget(remove_btn)

        # Save Setup Button
        save_btn = QPushButton("💾 Save Setup")
        save_btn.setFixedHeight(40)
        save_btn.setStyleSheet(f"background-color: {config.COLOR_PRIMARY}; color: white; font-weight: bold;")
        save_btn.clicked.connect(self._save_setup)
        layout.addWidget(save_btn)

        layout.addStretch()
        self.setLayout(layout)

    def _refresh_bottle_combos(self):
        """Refresh bottle dropdowns."""
        for input_dict in self.ingredient_inputs:
            combo = input_dict["combo"]
            combo.clear()
            combo.addItem("None", -1)
            for bottle in self.controller.bottles:
                combo.addItem(bottle.name, bottle.id)

    def showEvent(self, event):
        """Refresh bottle list when page becomes visible."""
        super().showEvent(event)
        self._refresh_bottle_combos()

    def _add_drink(self):
        """Add a new drink."""
        name = self.drink_name_input.text().strip()

        if not name:
            QMessageBox.warning(self, "Error", "Please enter a drink name!")
            return

        ingredients = []
        for ing_input in self.ingredient_inputs:
            bottle_id = ing_input["combo"].currentData()
            if bottle_id == -1:
                continue

            bottle_name = ing_input["combo"].currentText()
            shots = ing_input["shots"].value()
            ingredients.append(Ingredient(bottle_id, bottle_name, shots))

        if not ingredients:
            QMessageBox.warning(self, "Error", "Please select at least one ingredient!")
            return

        if self.controller.add_drink(name, ingredients):
            self.drink_name_input.clear()
            for ing_input in self.ingredient_inputs:
                ing_input["combo"].setCurrentIndex(0)
                ing_input["shots"].setValue(1)
            self._refresh_drinks_list()
            QMessageBox.information(self, "Success", "Drink added!")
        else:
            QMessageBox.warning(self, "Error", "Could not add drink (invalid recipe)!")

    def _remove_drink(self):
        """Remove selected drink."""
        if self.drinks_list.currentItem() is None:
            QMessageBox.warning(self, "Error", "Please select a drink!")
            return

        item_text = self.drinks_list.currentItem().text()
        drink_id = int(item_text.split()[0].strip("ID:"))
        self.controller.remove_drink(drink_id)
        self._refresh_drinks_list()

    def _refresh_drinks_list(self):
        """Refresh the drinks list display."""
        self.drinks_list.clear()
        for drink in self.controller.drinks:
            summary = drink.get_summary()
            item_text = f"ID:{drink.id} - {drink.name}: {summary}"
            self.drinks_list.addItem(item_text)

    def _save_setup(self):
        """Save the current setup to file."""
        try:
            if not self.controller.session_dir:
                QMessageBox.warning(self, "Error", "No session directory available!")
                return
            
            print("\n[SAVE] === Saving Setup ===")
            print(f"[SAVE] Session dir: {self.controller.session_dir}")
            print(f"[SAVE] Points: {len(self.controller.points)}")
            print(f"[SAVE] Bottles: {len(self.controller.bottles)}")
            print(f"[SAVE] Drinks: {len(self.controller.drinks)}")
            
            # Save all data
            self.controller.save_session()
            
            print("[SAVE] ✓ Setup saved successfully!")
            QMessageBox.information(self, "Success", 
                f"✓ Setup saved successfully!\n\n"
                f"Points: {len(self.controller.points)}\n"
                f"Bottles: {len(self.controller.bottles)}\n"
                f"Drinks: {len(self.controller.drinks)}\n\n"
                f"You can now load this setup from the welcome screen.")
        
        except Exception as e:
            print(f"[SAVE] ✗ Error: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "Error", f"Failed to save setup:\n{str(e)}")
