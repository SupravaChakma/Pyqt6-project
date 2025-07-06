from PyQt6.QtWidgets import QApplication, QWidget,QLabel,QPushButton,QVBoxLayout,QSlider

app = QApplication([])
def button_clicked():
    label.setText("<h1>Are you agree with this term</h1>")
    button.setText("Thanks for clicking!")

window = QWidget()

window.setWindowTitle("This is my first QT Application")

layout = QVBoxLayout(window)

label = QLabel("<h1>Are you agree with this term</h1>", parent=window)
button = QPushButton("Click here...", parent=window)
button.clicked.connect(button_clicked)

layout.addWidget(label)
layout.addWidget(button)


window.show()

app.exec()