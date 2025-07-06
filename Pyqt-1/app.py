from PyQt6.QtWidgets import QApplication, QWidget,QLabel

app = QApplication([])


window = QWidget() 
window.setWindowTitle('Welcome to my app')
label = QLabel("<h1> This is infomative text </h1>")

window.show() 
app.exec()