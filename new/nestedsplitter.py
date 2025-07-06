from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QTextEdit, QListWidget, QLabel
)
from PyQt6.QtCore import Qt
import sys

class SplitterWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nested Layouts with Splitter")

        # Horizontal splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left side: vertical layout inside a QWidget
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Left Panel - List"))
        left_layout.addWidget(QListWidget())
        left_widget.setLayout(left_layout)

        # Right side: vertical layout inside a QWidget
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Right Panel - Editor"))
        right_layout.addWidget(QTextEdit())
        right_widget.setLayout(right_layout)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)

        # Outer layout
        outer_layout = QHBoxLayout(self)
        outer_layout.addWidget(splitter)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SplitterWindow()
    window.show()
    sys.exit(app.exec())
