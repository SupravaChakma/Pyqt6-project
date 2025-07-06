from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QMainWindow
from PyQt6.QtCore import QSize

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("This is my first QT Application")
        self.setFixedSize(QSize(600,100))

        layout = QVBoxLayout()
        self.label = QLabel("<h1>Are you agree with this term</h1>")
        self.button = QPushButton("Click here...")
        self.button.clicked.connect(self.button_clicked)
        layout.addWidget(self.label)
        layout.addWidget(self.button)

        window = QWidget()
        window.setLayout(layout)  
        self.setCentralWidget(window)  

    def button_clicked(self):
        self.label.setText("<h1>Yo, the button was clicked</h1>")
        self.button.setText("Thanks for clicking")

app = QApplication([])
window = MainWindow()  
window.show()

app.exec()
