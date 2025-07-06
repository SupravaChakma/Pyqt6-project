import sys
import re
import pandas as pd
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTreeView, QTableView, QLineEdit, QMessageBox, QTextEdit, QVBoxLayout, QWidget, QMenuBar, QToolBar, QSizePolicy, QHBoxLayout
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem
from PyQt6.QtCore import QEvent, Qt, QAbstractTableModel
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Notepad")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        self._create_menu()
    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        #file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Edit")
        #actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&view")
        #about_menu.addAction(self.about_action)
        actions_menu = menubar.addMenu("&Help")
        #actions_menu.addAction(self.execute_action)
        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())