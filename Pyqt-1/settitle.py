from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication([])

window = QWidget()
window.setWindowTitle("MY First PyQT6 App")
window.show()

app.exec()