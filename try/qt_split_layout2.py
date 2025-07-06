import sys as sys
import pandas as pd
from PyQt6 import QtCore, QtGui, QtWidgets, uic
from PyQt6.QtWidgets import QApplication, QMainWindow, QToolBar, QWidget, QPlainTextEdit
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtCore import QEvent, QSize, Qt

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Load UI into this class instance
        uic.loadUi("C:/Users/suprava chakma/OneDrive/Documents/Pyqt/assets/qt_split_layout2.ui", self)
        self.adjust_splitter()
        
        self.setWindowTitle("Split Layout2")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png")) 
        
        main_widget = QWidget()

    def adjust_splitter(self):
        # Set initial splitter sizes (left: 25%, right: 75%)
        #self.horizontalSplitter.setSizes([200, 600])  # Absolute pixels
        
        # OR use stretch factors (requires widget size policies)
        self.horizontalSplitter.setStretchFactor(0, 1)  # Left panel
        self.horizontalSplitter.setStretchFactor(1, 3)  # Right panel
        
# Create and execute the Application
app = QtWidgets.QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
