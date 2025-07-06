from PyQt6.QtWidgets import QApplication, QWidget,QLabel,QPushButton

app = QApplication([])


window = QWidget()
window.setWindowTitle('Amazing PyQt app')
window.setGeometry(50,50,1000,200)

label = QLabel('<h1>This is an informative text message</h1>',parent=window)
button = QPushButton("Click here...", parent=window)
button.move(0,50)
window.show()  

app.exec()