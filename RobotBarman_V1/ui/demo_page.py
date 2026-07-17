"""
Demo mode page for Robot Barman GUI.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QListWidget, QListWidgetItem, QProgressBar, QMessageBox, QRadioButton,
    QButtonGroup, QFrame, QDialog, QTextEdit
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont
import config
from logic.setup_controller import SetupController
from data.models import Ingredient


class DemoPage(QWidget):
    """Demo mode page for ordering drinks."""

    def __init__(self, controller: SetupController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self._update_progress)
        self.progress_value = 0
        self.init_ui()

    def init_ui(self):
        """Initialize UI elements."""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Welcome message
        welcome = QLabel("Buongiorno! Vuoi un drink?")
        welcome_font = QFont()
        welcome_font.setPointSize(18)
        welcome_font.setBold(True)
        welcome.setFont(welcome_font)
        welcome.setAlignment(Qt.AlignCenter)
        layout.addWidget(welcome)

        layout.addSpacing(20)

        # Mode selection
        mode_label = QLabel("Select ordering mode:")
        mode_font = QFont()
        mode_font.setBold(True)
        mode_label.setFont(mode_font)
        layout.addWidget(mode_label)

        # Create radio button group to ensure only one is selected
        self.mode_group = QButtonGroup()

        # Preset drink mode
        preset_frame = QFrame()
        preset_layout = QVBoxLayout()

        self.preset_radio = QRadioButton("Choose a preset drink")
        self.preset_radio.setChecked(True)
        self.preset_radio.toggled.connect(self._on_mode_changed)
        self.mode_group.addButton(self.preset_radio, 0)
        preset_layout.addWidget(self.preset_radio)

        preset_combo_layout = QHBoxLayout()
        preset_combo_layout.addSpacing(20)
        preset_combo_layout.addWidget(QLabel("Drink:"))
        self.preset_combo = QComboBox()
        self._refresh_preset_drinks()
        preset_combo_layout.addWidget(self.preset_combo)
        preset_combo_layout.addStretch()
        preset_layout.addLayout(preset_combo_layout)

        preset_frame.setLayout(preset_layout)
        layout.addWidget(preset_frame)

        # Custom drink mode
        custom_frame = QFrame()
        custom_layout = QVBoxLayout()

        self.custom_radio = QRadioButton("Create your own drink")
        self.custom_radio.toggled.connect(self._on_mode_changed)
        self.mode_group.addButton(self.custom_radio, 1)
        custom_layout.addWidget(self.custom_radio)

        # Ingredients section
        ing_label = QLabel("Select ingredients (max 3):")
        ing_font = QFont()
        ing_font.setPointSize(10)
        ing_label.setFont(ing_font)
        custom_layout.addWidget(ing_label)

        self.custom_ingredients = []
        for i in range(config.MAX_BOTTLES_PER_DRINK):
            ing_layout = QHBoxLayout()
            ing_layout.addSpacing(40)
            ing_layout.addWidget(QLabel(f"Ingredient {i+1}:"))

            combo = QComboBox()
            combo.addItem("None", -1)
            for bottle in self.controller.bottles:
                combo.addItem(bottle.name, bottle.id)
            self.custom_ingredients.append({"combo": combo})
            ing_layout.addWidget(combo)

            shots_label = QLabel("Shots:")
            shots_spin = self._create_shots_spin()
            ing_layout.addWidget(shots_label)
            ing_layout.addWidget(shots_spin)
            self.custom_ingredients[i]["shots"] = shots_spin

            ing_layout.addStretch()
            custom_layout.addLayout(ing_layout)

        custom_frame.setLayout(custom_layout)
        layout.addWidget(custom_frame)

        layout.addSpacing(20)

        # FEATURE #3: Edit Setup button
        edit_setup_btn = QPushButton("⚙️ Edit Setup (Password Required)")
        edit_setup_btn.setFixedHeight(40)
        edit_setup_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {config.COLOR_PRIMARY};
                color: white;
                font-weight: bold;
                border-radius: 5px;
            }}
            QPushButton:hover {{
                background-color: {config.COLOR_PRIMARY}dd;
            }}
        """)
        edit_setup_btn.clicked.connect(self._edit_setup)
        layout.addWidget(edit_setup_btn)

        layout.addSpacing(10)

        # FEATURE #2: Low bottle warning banner
        self.warning_label = QLabel("")
        self.warning_label.setAlignment(Qt.AlignCenter)
        self.warning_label.setVisible(False)
        self.warning_label.setStyleSheet(f"""
            background-color: {config.COLOR_WARNING};
            color: white;
            padding: 10px;
            border-radius: 5px;
            font-weight: bold;
        """)
        layout.addWidget(self.warning_label)
        
        # Check for low bottles on startup
        self._check_low_bottles()

        # Order button
        order_btn = QPushButton("🍹 VAI! (Order)")
        order_btn.setFixedHeight(50)
        order_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {config.COLOR_SUCCESS};
                color: white;
                font-weight: bold;
                font-size: 14px;
                border-radius: 5px;
            }}
            QPushButton:hover {{
                background-color: #45a049;
            }}
        """)
        order_btn.clicked.connect(self._order_drink)
        layout.addWidget(order_btn)

        layout.addSpacing(10)

        # Progress section
        self.progress_label = QLabel("")
        self.progress_label.setAlignment(Qt.AlignCenter)
        self.progress_label.setVisible(False)
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 2px solid #ccc;
                border-radius: 5px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background-color: {config.COLOR_SUCCESS};
            }}
        """)
        layout.addWidget(self.progress_bar)

        layout.addStretch()
        self.setLayout(layout)

    def _create_shots_spin(self):
        """Create a shots spin box."""
        from PyQt5.QtWidgets import QSpinBox
        spin = QSpinBox()
        spin.setMinimum(1)
        spin.setMaximum(config.MAX_SHOTS_PER_BOTTLE)
        spin.setValue(1)
        return spin

    def _on_mode_changed(self):
        """Handle mode radio button changes."""
        pass  # Just for toggling visibility

    def _refresh_preset_drinks(self):
        """Refresh preset drinks dropdown."""
        self.preset_combo.clear()
        for drink in self.controller.drinks:
            self.preset_combo.addItem(drink.name, drink.id)

    def _order_drink(self):
        """Process drink order and execute it."""
        if self.preset_radio.isChecked():
            # Check if there are any drinks available
            if len(self.controller.drinks) == 0:
                QMessageBox.warning(self, "Error", "No preset drinks available. Please create drinks in Setup mode first!")
                return
            
            drink_id = self.preset_combo.currentData()
            if drink_id is None or drink_id == -1:
                QMessageBox.warning(self, "Error", "Please select a drink!")
                return

            drink = next((d for d in self.controller.drinks if d.id == drink_id), None)
            if drink:
                # FEATURE #2: Check if we can make this drink
                can_make, reason = self.controller.can_make_drink(drink)
                if not can_make:
                    QMessageBox.warning(self, "Cannot Make Drink", reason)
                    return
                
                # Execute the drink!
                self._execute_drink(drink)
                
        else:
            # Custom drink
            ingredients = []
            for ing_input in self.custom_ingredients:
                bottle_id = ing_input["combo"].currentData()
                if bottle_id == -1:
                    continue

                bottle_name = ing_input["combo"].currentText()
                shots = ing_input["shots"].value()
                ingredients.append(Ingredient(bottle_id, bottle_name, shots))

            if not ingredients:
                QMessageBox.warning(self, "Error", "Please select at least one ingredient!")
                return

            if len(ingredients) > config.MAX_BOTTLES_PER_DRINK:
                QMessageBox.warning(self, "Error", f"Maximum {config.MAX_BOTTLES_PER_DRINK} ingredients!")
                return

            # FEATURE #2: Check inventory for custom drink
            temp_drink = Drink(id=999, name="Custom", ingredients=ingredients)
            can_make, reason = self.controller.can_make_drink(temp_drink)
            if not can_make:
                QMessageBox.warning(self, "Cannot Make Drink", reason)
                return
            
            # Execute the custom drink!
            self._execute_drink(temp_drink)

    def _execute_drink(self, drink):
        """Execute a drink using the DrinkExecutor."""
        try:
            print("\n[DEMO] === Starting Drink Execution ===")
            
            # Check robot connection
            robot = self.controller.robot if hasattr(self.controller, 'robot') else None
            if not robot or not robot.connected:
                QMessageBox.warning(self, "Error", 
                    "❌ Robot not connected!\n\n"
                    "Go to Setup Page 1 and verify robot connection.")
                return
            
            # Show progress dialog
            progress_dialog = QDialog(self)
            progress_dialog.setWindowTitle(f"Making {drink.name}")
            progress_dialog.setGeometry(100, 100, 600, 500)
            progress_dialog.setModal(True)
            
            layout = QVBoxLayout()
            
            # Title
            title = QLabel(f"🤖 Making {drink.name}...")
            title_font = QFont()
            title_font.setPointSize(16)
            title_font.setBold(True)
            title.setFont(title_font)
            layout.addWidget(title)
            
            # Status text area
            status_text = QTextEdit()
            status_text.setReadOnly(True)
            status_text.setFont(QFont("Courier", 10))
            status_text.setText("[STARTING EXECUTION...]\n\n")
            layout.addWidget(status_text)
            
            # Progress bar
            progress_bar = QProgressBar()
            progress_bar.setMaximum(100)
            progress_bar.setValue(0)
            layout.addWidget(progress_bar)
            
            # Close button
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(progress_dialog.accept)
            close_btn.setEnabled(False)
            layout.addWidget(close_btn)
            
            progress_dialog.setLayout(layout)
            progress_dialog.show()
            
            # Status callback function
            def status_callback(message):
                """Update UI with status messages."""
                try:
                    status_text.append(message)
                    # Move scrollbar to bottom
                    status_text.verticalScrollBar().setValue(
                        status_text.verticalScrollBar().maximum()
                    )
                    # Update progress bar
                    current_value = progress_bar.value()
                    progress_bar.setValue(min(current_value + 1, 95))
                    # Allow UI to update
                    from PyQt5.QtWidgets import QApplication
                    QApplication.processEvents()
                except Exception as e:
                    print(f"[CALLBACK] Error: {e}")
            
            # Execute the drink
            from logic.drink_executor import execute_drink_from_ui
            
            print(f"[DEMO] Executing drink: {drink.name}")
            print(f"[DEMO] Robot: {robot}")
            print(f"[DEMO] Points: {len(self.controller.points)}")
            print(f"[DEMO] Bottles: {len(self.controller.bottles)}")
            
            success = execute_drink_from_ui(
                drink,
                robot,
                self.controller.points,
                self.controller.bottles,
                status_callback
            )
            
            # After execution
            progress_bar.setValue(100)
            close_btn.setEnabled(True)
            
            if success:
                status_text.append("\n" + "="*60)
                status_text.append("✅ DRINK COMPLETED SUCCESSFULLY!")
                status_text.append("="*60)
                
                # Use shots from bottles
                self.controller.use_shots(drink)
                
                # Check for low bottles
                self._check_low_bottles()
                
                # Show completion message
                print("[DEMO] ✓ Drink execution complete!")
                QMessageBox.information(self, "Success", 
                    f"✅ {drink.name} completed successfully! 🍹\n\n"
                    "Ready for next drink!")
            else:
                status_text.append("\n" + "="*60)
                status_text.append("❌ DRINK EXECUTION FAILED!")
                status_text.append("="*60)
                
                print("[DEMO] ✗ Drink execution failed!")
                QMessageBox.warning(self, "Error", 
                    f"Failed to complete {drink.name}\n\n"
                    "Check console for details.")
        
        except Exception as e:
            print(f"[DEMO] Exception: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Error", 
                f"Unexpected error:\n{str(e)}")

    # FEATURE #2: Check for low bottles and show warning
    def _check_low_bottles(self):
        """Check for low bottles and show warning banner."""
        low_bottles = self.controller.get_low_bottles()
        if low_bottles:
            bottle_names = ", ".join([b.name for b in low_bottles])
            self.warning_label.setText(f"⚠️ Low Stock: {bottle_names} - Refill Now?")
            self.warning_label.setVisible(True)
            
            # Auto-show refill dialog for first low bottle
            if len(low_bottles) > 0:
                self._show_refill_dialog(low_bottles[0])
        else:
            self.warning_label.setVisible(False)

    # FEATURE #2: Refill bottle dialog
    def _show_refill_dialog(self, bottle):
        """Show refill dialog for a bottle."""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Refill {bottle.name}")
        dialog.setGeometry(200, 200, 400, 150)
        
        layout = QVBoxLayout()
        
        label = QLabel(f"Refill bottle: {bottle.name}\nOld volume: {bottle.current_volume_ml:.0f}ml")
        layout.addWidget(label)
        
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("New volume (ml):"))
        volume_spin = QDoubleSpinBox()
        volume_spin.setMaximum(10000)
        volume_spin.setValue(bottle.initial_volume_ml)
        volume_layout.addWidget(volume_spin)
        layout.addLayout(volume_layout)
        
        button_layout = QHBoxLayout()
        
        ok_btn = QPushButton("Refill")
        ok_btn.clicked.connect(lambda: self._do_refill(bottle.id, volume_spin.value(), dialog))
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        dialog.exec_()

    def _do_refill(self, bottle_id: int, new_volume: float, dialog):
        """Perform the refill operation."""
        self.controller.refill_bottle(bottle_id, new_volume)
        self.controller.save_session()
        QMessageBox.information(self, "Success", "Bottle refilled!")
        dialog.accept()
        self._check_low_bottles()

    # FEATURE #3: Edit setup with password
    def _edit_setup(self):
        """Edit setup with password protection."""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit Setup - Password Required")
        dialog.setGeometry(200, 200, 350, 120)
        
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Enter password to edit setup:"))
        
        password_input = QLineEdit()
        password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(password_input)
        
        button_layout = QHBoxLayout()
        
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(lambda: self._check_password(password_input.text(), dialog))
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        dialog.exec_()

    def _check_password(self, password: str, dialog):
        """Check password and enter edit mode if correct."""
        if password == config.SETUP_PASSWORD:
            dialog.accept()
            # Emit signal to parent to switch to setup mode
            # For now, we'll just show a message
            QMessageBox.information(self, "Success", "Switching to Setup Mode...\n\nNote: This feature requires parent window support.")
            # TODO: Emit signal to MainWindow to enter edit setup mode
        else:
            QMessageBox.warning(self, "Error", "Incorrect password!")


    def _start_drink_preparation(self, drink_name: str):
        """Start the drink preparation animation."""
        self.progress_label.setText(f"Work in progress... Making {drink_name}")
        self.progress_label.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_value = 0

        self.progress_timer.start(50)  # Update every 50ms

    def _update_progress(self):
        """Update progress bar."""
        self.progress_value += 2
        self.progress_bar.setValue(self.progress_value)

        if self.progress_value >= 100:
            self.progress_timer.stop()
            self.progress_label.setText("✓ Drink ready! Enjoy! 🍹")
            self.progress_label.setStyleSheet(f"color: {config.COLOR_SUCCESS}; font-weight: bold;")

            # Reset after 3 seconds
            QTimer.singleShot(3000, self._reset_after_order)

    def _reset_after_order(self):
        """Reset UI after order is complete."""
        self.progress_label.setVisible(False)
        self.progress_bar.setVisible(False)
        self.progress_label.setStyleSheet("")
        self.progress_label.setText("")
        # FEATURE #2: Save session after drink is made (inventory updated)
        self.controller.save_session()
