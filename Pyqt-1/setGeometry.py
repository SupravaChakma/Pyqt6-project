from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication([])

window = QWidget()
window.setWindowTitle('PyQt6 App')
window.setGeometry(50,50,1000,200)
window.show()

app.exec()