from PyQt6.QtCore import Qt
from PyQt6 import QtCore
from PyQt6.QtWidgets import QApplication, QMainWindow, QListWidgetItem
from PyQt6.uic import loadUi

class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        loadUi("main.ui", self)
        todos = ["Walk dog", "Buy groceries", "Send email", "Call bank", "Clean house"]
        
        for todo in todos:
            item = QListWidgetItem(todo)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)  # Fix for PyQt6
            item.setCheckState(Qt.CheckState.Unchecked)
            self.todo_listWidget.addItem(item)
if __name__ == '__main__':
    app = QApplication([])
    window = Main()
    window.show()
    app.exec()
