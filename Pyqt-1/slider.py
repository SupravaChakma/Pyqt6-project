from PyQt6.QtWidgets import QApplication, QWidget,QLabel,QPushButton,QVBoxLayout,QSlider

app = QApplication([])

window = QWidget()

window.setWindowTitle("This is my first QT Application")
window.setGeometry(50,50,1000,600)

layout = QVBoxLayout(window)

label = QLabel("<h1>Are you agree with this term</h1>", parent=window)
button = QPushButton("Click here...", parent=window)
slider = QSlider()
slider.setMinimum(0)
slider.setMaximum(3000)

layout.addWidget(label)
layout.addWidget(button)
layout.addWidget(slider)

window.show()

app.exec()