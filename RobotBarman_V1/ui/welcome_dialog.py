"""
Welcome dialog for Robot Barman GUI.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QMessageBox, QComboBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import config


class WelcomeDialog(QDialog):
    """Welcome screen with Setup/Demo buttons."""

    setup_selected = pyqtSignal()
    demo_selected = pyqtSignal()
    load_selected = pyqtSignal(str)  # Emits the session directory path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(config.WINDOW_TITLE)
        self.setGeometry(100, 100, 600, 400)
        self.setModal(True)
        self.password_dialog = None
        self.init_ui()

    def init_ui(self):
        """Initialize UI elements."""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("🤖 Robot Barman")
        title_font = QFont()
        title_font.setPointSize(32)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel("Mixed Drink Preparation System")
        subtitle_font = QFont()
        subtitle_font.setPointSize(14)
        subtitle.setFont(subtitle_font)
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        # Spacer
        layout.addSpacing(40)

        # Buttons layout
        button_layout = QHBoxLayout()
        button_layout.setSpacing(20)

        # Create font for buttons
        setup_font = QFont()
        setup_font.setPointSize(14)

        # Load button (carica setup salvato)
        load_btn = QPushButton("📂 Load Setup")
        load_btn.setFixedHeight(60)
        load_btn.setFixedWidth(150)
        load_btn.setStyleSheet(self._get_button_style(config.COLOR_WARNING))
        load_btn.setFont(setup_font)
        load_btn.clicked.connect(self._on_load_clicked)
        button_layout.addWidget(load_btn)

        # Setup button
        setup_btn = QPushButton("⚙️ Setup")
        setup_btn.setFixedHeight(60)
        setup_btn.setFixedWidth(150)
        setup_btn.setStyleSheet(self._get_button_style(config.COLOR_PRIMARY))
        setup_btn.setFont(setup_font)
        setup_btn.clicked.connect(self._on_setup_clicked)
        button_layout.addWidget(setup_btn)

        # Demo button
        demo_btn = QPushButton("🍹 Demo")
        demo_btn.setFixedHeight(60)
        demo_btn.setFixedWidth(150)
        demo_btn.setStyleSheet(self._get_button_style(config.COLOR_SUCCESS))
        demo_btn.setFont(setup_font)
        demo_btn.clicked.connect(self._on_demo_clicked)
        button_layout.addWidget(demo_btn)

        layout.addLayout(button_layout)
        layout.addStretch()

        self.setLayout(layout)

    def _on_setup_clicked(self):
        """Handle Setup button click - show password dialog."""
        password, ok = self._show_password_dialog()
        if ok and password == config.SETUP_PASSWORD:
            self.setup_selected.emit()
            self.accept()
        elif ok:
            QMessageBox.warning(self, "Error", "Incorrect password!")

    def _on_demo_clicked(self):
        """Handle Demo button click."""
        self.demo_selected.emit()
        self.accept()

    def _on_load_clicked(self):
        """Handle Load Setup button click - show list of saved setups."""
        import os
        from pathlib import Path
        
        # Get list of saved setups
        setups_dir = config.SETUPS_DIR
        Path(setups_dir).mkdir(parents=True, exist_ok=True)
        
        if not os.path.exists(setups_dir):
            QMessageBox.warning(self, "Error", "No setups directory found!")
            return
        
        # Get list of setup directories
        setup_dirs = []
        for item in os.listdir(setups_dir):
            full_path = os.path.join(setups_dir, item)
            if os.path.isdir(full_path) and item.endswith("_setup"):
                setup_dirs.append((item, full_path))
        
        if not setup_dirs:
            QMessageBox.warning(self, "No Setups", "No saved setups found!\nPlease create one first.")
            return
        
        # Sort by most recent first
        setup_dirs.sort(reverse=True)
        
        # Show selection dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Load Setup")
        dialog.setGeometry(200, 200, 500, 300)
        dialog.setModal(True)
        
        layout = QVBoxLayout()
        
        label = QLabel("Select a setup to load:")
        layout.addWidget(label)
        
        # Create combo box with setup options
        combo = QComboBox()
        for setup_name, setup_path in setup_dirs:
            # Format: "2024-05-27 15:30:45" from "2024-05-27_15-30-45_setup"
            display_name = setup_name.replace("_setup", "").replace("_", " ").replace("-", ":")
            combo.addItem(display_name, setup_path)
        
        layout.addWidget(combo)
        
        # Buttons
        button_layout = QHBoxLayout()
        load_btn = QPushButton("Load")
        cancel_btn = QPushButton("Cancel")
        load_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(load_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        if dialog.exec_() == QDialog.Accepted:
            selected_path = combo.currentData()
            self.load_selected.emit(selected_path)
            self.accept()

    def _show_password_dialog(self) -> tuple:
        """Show password entry dialog."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Enter Password")
        dialog.setGeometry(200, 200, 300, 150)
        dialog.setModal(True)

        layout = QVBoxLayout()

        label = QLabel("Enter Setup Password:")
        layout.addWidget(label)

        password_input = QLineEdit()
        password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(password_input)

        button_layout = QHBoxLayout()

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)
        dialog.setLayout(layout)

        result = dialog.exec_()
        return (password_input.text(), result == QDialog.Accepted)

    @staticmethod
    def _get_button_style(color: str) -> str:
        """Get button stylesheet."""
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {color}dd;
            }}
            QPushButton:pressed {{
                background-color: {color}aa;
            }}
        """
