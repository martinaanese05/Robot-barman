"""
Main application window for Robot Barman GUI.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QStackedWidget, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
import config
from logic.setup_controller import SetupController
from ui.welcome_dialog import WelcomeDialog
from ui.setup_pages import SetupPage1, SetupPage2, SetupPage3
from ui.demo_page import DemoPage


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.controller = SetupController()
        self.current_page = -1
        self.init_ui()
        # FEATURE #4: Window management - set window properties
        self._setup_window_position()
        self.show_welcome()

    def init_ui(self):
        """Initialize main window UI."""
        self.setWindowTitle(config.WINDOW_TITLE)
        self.setGeometry(100, 100, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout()

        # Page indicator
        self.page_indicator = QLabel("")
        self.page_indicator.setAlignment(Qt.AlignCenter)
        page_font = QFont()
        page_font.setPointSize(12)
        page_font.setBold(True)
        self.page_indicator.setFont(page_font)
        main_layout.addWidget(self.page_indicator)

        # Stacked widget for pages
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.addStretch()

        self.prev_btn = QPushButton("← Previous")
        self.prev_btn.setFixedWidth(120)
        self.prev_btn.clicked.connect(self.go_to_previous_page)
        nav_layout.addWidget(self.prev_btn)

        self.next_btn = QPushButton("Next →")
        self.next_btn.setFixedWidth(120)
        self.next_btn.clicked.connect(self.go_to_next_page)
        nav_layout.addWidget(self.next_btn)

        self.finish_btn = QPushButton("Finish")
        self.finish_btn.setFixedWidth(100)
        self.finish_btn.setStyleSheet(f"background-color: {config.COLOR_SUCCESS}; color: white;")
        self.finish_btn.clicked.connect(self.finish_setup)
        nav_layout.addWidget(self.finish_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setFixedWidth(100)
        self.cancel_btn.setStyleSheet(f"background-color: {config.COLOR_DANGER}; color: white;")
        self.cancel_btn.clicked.connect(self.cancel_setup)
        nav_layout.addWidget(self.cancel_btn)

        nav_layout.addStretch()
        main_layout.addLayout(nav_layout)

        central_widget.setLayout(main_layout)

    def show_welcome(self):
        """Show welcome dialog."""
        welcome = WelcomeDialog(self)
        welcome.setup_selected.connect(self.start_setup_mode)
        welcome.demo_selected.connect(self.start_demo_mode)
        welcome.load_selected.connect(self.start_load_mode)
        welcome.exec_()

    def start_setup_mode(self):
        """Start setup workflow."""
        self.controller.start_new_session()
        self._setup_setup_pages()
        self.go_to_page(0)

    def start_load_mode(self, session_dir: str):
        """Start setup workflow with loaded data."""
        print(f"[LOAD] Loading setup from: {session_dir}")
        self.controller.load_session(session_dir)
        self._setup_setup_pages()
        self.go_to_page(0)
        print("[LOAD] ✓ Setup loaded successfully!")

    def start_demo_mode(self):
        """Start demo mode."""
        # Load latest setup
        latest_setup = self.controller.data_manager.load_latest_setup()
        if latest_setup:
            self.controller.load_session(latest_setup)
        else:
            QMessageBox.warning(self, "Error", "No previous setup found. Please run Setup first.")
            self.show_welcome()
            return

        # Clear stacked widget
        while self.stacked_widget.count() > 0:
            self.stacked_widget.removeWidget(self.stacked_widget.widget(0))

        # Add demo page
        demo_page = DemoPage(self.controller)
        self.stacked_widget.addWidget(demo_page)

        # Update UI
        self.page_indicator.setText("Demo Mode")
        self.prev_btn.setVisible(False)
        self.next_btn.setVisible(False)
        self.finish_btn.setVisible(False)
        self.cancel_btn.setText("← Back")
        self.cancel_btn.clicked.disconnect()
        self.cancel_btn.clicked.connect(self.show_welcome)

        self.stacked_widget.setCurrentIndex(0)

    def _setup_setup_pages(self):
        """Setup the three configuration pages."""
        # Clear stacked widget
        while self.stacked_widget.count() > 0:
            self.stacked_widget.removeWidget(self.stacked_widget.widget(0))

        # Create pages
        page1 = SetupPage1(self.controller)
        page2 = SetupPage2(self.controller)
        page3 = SetupPage3(self.controller)

        self.stacked_widget.addWidget(page1)
        self.stacked_widget.addWidget(page2)
        self.stacked_widget.addWidget(page3)

        # Reset UI
        self.prev_btn.setVisible(True)
        self.next_btn.setVisible(True)
        self.finish_btn.setVisible(True)
        self.cancel_btn.setText("Cancel")
        self.cancel_btn.clicked.disconnect()
        self.cancel_btn.clicked.connect(self.cancel_setup)

    def go_to_page(self, page_num: int):
        """Navigate to a specific page."""
        if page_num < 0 or page_num >= self.stacked_widget.count():
            return

        self.current_page = page_num
        self.stacked_widget.setCurrentIndex(page_num)

        # Update page indicator
        total_pages = self.stacked_widget.count()
        self.page_indicator.setText(f"Page {page_num + 1} of {total_pages}")

        # Update button visibility
        self.prev_btn.setEnabled(page_num > 0)
        self.next_btn.setEnabled(page_num < total_pages - 1)
        self.next_btn.setVisible(page_num < total_pages - 1)
        self.finish_btn.setVisible(page_num == total_pages - 1)

    def go_to_previous_page(self):
        """Navigate to previous page."""
        if self.current_page > 0:
            self.go_to_page(self.current_page - 1)

    def go_to_next_page(self):
        """Navigate to next page."""
        total = self.stacked_widget.count()
        if self.current_page < total - 1:
            self.go_to_page(self.current_page + 1)

    def finish_setup(self):
        """Finish setup and save configuration."""
        reply = QMessageBox.question(
            self,
            "Confirm",
            "Save this configuration and finish setup?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.controller.save_session()
            QMessageBox.information(self, "Success", "Setup saved successfully!")
            self.show_welcome()

    def cancel_setup(self):
        """Cancel setup."""
        reply = QMessageBox.question(
            self,
            "Confirm",
            "Cancel setup? Any unsaved changes will be lost.",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.show_welcome()

    # FEATURE #4: Window Management methods
    def _setup_window_position(self):
        """Setup window position on preferred screen."""
        from PyQt5.QtWidgets import QApplication
        
        screens = QApplication.screens()
        
        if len(screens) > 1:
            # Multiple monitors detected
            if hasattr(config, 'PREFERRED_SCREEN'):
                screen_idx = min(config.PREFERRED_SCREEN, len(screens) - 1)
            else:
                screen_idx = 0
            
            screen = screens[screen_idx]
            geometry = screen.geometry()
            
            # Position window on selected screen
            self.setGeometry(
                geometry.x() + 50,
                geometry.y() + 50,
                config.WINDOW_WIDTH,
                config.WINDOW_HEIGHT
            )
        else:
            # Single screen - use default centering
            self.setGeometry(100, 100, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)

    def _single_window_mode(self):
        """Ensure only one window is active at a time."""
        # This is automatically handled by using QStackedWidget
        # which shows only one page at a time
        pass

    def closeEvent(self, event):
        """Save window position before closing."""
        # FEATURE #4: Save window geometry for next session
        if not hasattr(config, 'SAVED_GEOMETRY'):
            config.SAVED_GEOMETRY = self.saveGeometry()
        event.accept()
