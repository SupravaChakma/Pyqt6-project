from PyQt6.QtWidgets import QApplication, QWidget,QLabel,QPushButton,QVBoxLayout,QSlider

app = QApplication([])

window = QWidget()

window.setWindowTitle("This is my first QT Application")

layout = QVBoxLayout(window)

label = QLabel("<h1>Are you agree with this term</h1>", parent=window)
button = QPushButton("Click here...", parent=window)
button.clicked.connect(
    lambda: label.setText("<h1>Yoo, the button was clicked</h1>")
)

layout.addWidget(label)
layout.addWidget(button)


window.show()

app.exec()