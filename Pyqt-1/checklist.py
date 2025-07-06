from PyQt6.QtCore import Qt
from PyQt6 import QtCore
from PyQt6.QtWidgets import QApplication, QMainWindow, QListWidgetItem,QLabel,QVBoxLayout
from PyQt6.uic import loadUi

class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        loadUi("main.ui", self)
        todos = ["Suprava", "Moitrayonee", "Lima", "Mithayan", "Siam"]
        
        for todo in todos:
            item = QListWidgetItem(todo)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.todo_listWidget.addItem(item)
            self.toggleall_button.clicked.connect(self.toggle_all)

    def toggle_all(self):
        for i in range(self.todo_listWidget.count()):
            item = self.todo_listWidget.item(i)
            if item.checkState() == QtCore.Qt.Checked:
                item.setCheckState(QtCore.Qt.Unchecked)
if __name__ == '__main__':
    app = QApplication([])
    window = Main()
    window.show()
    app.exec()
