from PyQt6.QtWidgets import QApplication, QWidget,QLabel,QPushButton,QVBoxLayout

app = QApplication([])

window = QWidget()

window.setWindowTitle("This is my first QT Application")
window.setGeometry(50,50,1000,600)

layout = QVBoxLayout(window)

label = QLabel("<h1>Are you agree with this term</h1>", parent=window)
button = QPushButton("Click here...", parent=window)

layout.addWidget(label)
layout.addWidget(button)

window.show()

app.exec()