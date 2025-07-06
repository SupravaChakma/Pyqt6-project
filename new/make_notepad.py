import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTreeView, QTableView, QLineEdit,QTextEdit, QVBoxLayout, QWidget
from PyQt6.QtGui import QIcon,QAction
from PyQt6.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Notepad")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        
        # Add a status bar as footer
        self.status = self.statusBar()
        #self.status.showMessage("This is the footer text.")
        
        # Create main widgets
        self.querytext_input = QTextEdit()

        # Setup main layout
        splitter = QSplitter(Qt.Orientation.Vertical)

        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.addWidget(self.querytext_input)
        splitter.addWidget(panel)
        
        splitter.setSizes([300, 900])
        self.setCentralWidget(splitter)
     
        self._create_actions()
        self._create_menu()

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
    
        
        self.execute1_action = QAction(QIcon("assets/execute_icon.png"),"Execute1", self)
        #self.execute1_action.triggered.connect(self.execute_action1)
        self.execute2_action = QAction(QIcon("assets/execute_icon.png"),"Execute2", self)
        #self.execute2_action.triggered.connect(self.execute_action2)

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Edit")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&View")
        about_menu.addAction(self.execute_action)

        self.setGeometry(100, 100, 900, 450)
        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())