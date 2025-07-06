import sys
from PyQt6.QtWidgets import QApplication, QWidget, QLineEdit, QVBoxLayout
from PyQt6.QtCore import Qt

class MyApp(QWidget):
    def __init__(self):
        super().__init__()
        self.window_width, self.window_height = 700, 500
        self.resize(self.window_width, self.window_height)

        layout = QVBoxLayout()
        self.setLayout(layout)

        lineEdits = {}

       
        lineEdits['NoEcho'] = QLineEdit()
        lineEdits['Normal'] = QLineEdit()
        lineEdits['password'] = QLineEdit()
        lineEdits['passwordEchoOnEdit'] = QLineEdit()

        for item in lineEdits.values():
            layout.addWidget(item)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet("""
        QWidget {
            font-size: 17px;
            color: white;
            background-color: black;
        }
    """)
    window = MyApp()
    window.show()
    sys.exit(app.exec())
