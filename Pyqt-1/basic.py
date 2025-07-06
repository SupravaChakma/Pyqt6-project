from PyQt6.QtWidgets import QApplication, QWidget, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QMainWindow
from PyQt6.QtGui import QIcon

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Hello App')
        self.setWindowIcon(QIcon("qt.png"))
        self.resize(500, 350)

        layout = QVBoxLayout()
        self.setLayout(layout)

        self.inputField = QLineEdit()
        layout.addWidget(self.inputField)

        self.button = QPushButton("Click Me")
        layout.addWidget(self.button)

        self.output = QTextEdit()
        layout.addWidget(self.output)

app = QApplication([])
window = MainWindow()
window.show()
app.exec()
