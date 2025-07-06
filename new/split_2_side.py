from PyQt6.QtWidgets import(
    QApplication, QWidget, QMainWindow,QSplitter,
    QVBoxLayout, QLineEdit, QTextEdit,QTreeView
)
from PyQt6.QtCore import Qt
import sys
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calculator")
        self.setGeometry(100,100,1000,750)
        self.text_edit = QTextEdit()
        self.tree_view = QTreeView()
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.tree_view)
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(self.text_edit)
        vertical_splitter.addWidget()

        main_splitter.addWidget(left_panel)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(self.text_edit)
        
        main_splitter.addWidget(right_panel)
        self.setCentralWidget(main_splitter)
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())