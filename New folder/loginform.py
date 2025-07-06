from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QPushButton, QApplication,
    QGridLayout, QLabel, QLineEdit
)
from PyQt6.QtGui import QIcon

class Window(QWidget):
    def __init__(self):
        super().__init__()
        layout = QGridLayout()
        layout.setContentsMargins(20,20,20,20)
        layout.setSpacing(10)
        self.setWindowTitle("Login Window")
        self.setLayout(layout)
        self.setWindowIcon(QIcon("qt.png"))
        title = QLabel("Login Form")
        layout.addWidget(title, 0, 0, 1, 3, Qt.AlignmentFlag.AlignCenter)

        user = QLabel("Username")
        layout.addWidget(user, 1, 0)

        pwd = QLabel("Password")
        layout.addWidget(pwd, 2, 0)

        self.input1 = QLineEdit()  
        layout.addWidget(self.input1, 1, 1, 1, 2)

        self.input2 = QLineEdit()
        self.input2.setEchoMode(QLineEdit.EchoMode.Password)  
        layout.addWidget(self.input2, 2, 1, 1, 2)

        button1 = QPushButton("Register")
        layout.addWidget(button1, 3, 1)

        button2 = QPushButton("Login")
        button2.clicked.connect(self.login)
        layout.addWidget(button2, 3, 2)

    def login(self):
        if self.input1.text() == "Suprava" and self.input2.text() == "123456":
            print("Username and Password are correct")
        else:
            print("Invalid username or password")

app = QApplication([])
window = Window()
window.show()
app.exec()
