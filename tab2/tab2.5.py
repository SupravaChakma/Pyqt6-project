import sys
from PyQt6.QtWidgets import QApplication,QWidget, QMainWindow,QToolBar,QSizePolicy 
    
from PyQt6.QtGui import QAction, QIcon



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
        
        self.about_action = QAction(QIcon("assets/logout_icon.png"),"About", self)
    
    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&About")
        about_menu.addAction(self.about_action)
    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        
        left_spacer = QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addAction(self.exit_action)
        toolbar.addWidget(left_spacer)
        
        #toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        #toolbar.addAction(self.about_action)
                  
        toolbar.addWidget(right_spacer)
        toolbar.addAction(self.about_action)
        self.addToolBar(toolbar)
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())