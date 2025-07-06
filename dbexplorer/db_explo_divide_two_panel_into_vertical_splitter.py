import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTreeView, QTableView, QLineEdit,QTextEdit, QVBoxLayout, QWidget
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Explorer")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        self.status = self.statusBar()
        self.tree_view = QTreeView()
        self.query_input = QLineEdit()
        self.query_input.setText("Write the query")
        self.query_input.setReadOnly(True)
        self.querytext_input = QTextEdit()
        self.textEditor = QTextEdit()
        self.result_table = QTableView()

        horizontal_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(horizontal_splitter)
        #left_splitter = QSplitter(Qt.Orientation.Vertical)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.tree_view)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(self.textEditor)
        vertical_splitter.addWidget(self.tree_view)
        left_layout.addWidget(vertical_splitter)
        vertical_splitter.setSizes([240, 360])
        horizontal_splitter.addWidget(left_panel)
        #end of left panel
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(self.query_input)
        vertical_splitter.addWidget(self.querytext_input)
        vertical_splitter.addWidget(self.result_table)
        vertical_splitter.setSizes([300,300])
        right_layout.addWidget(vertical_splitter)
        horizontal_splitter.addWidget(right_panel)   
        horizontal_splitter.setSizes([300, 900])
        self.setCentralWidget(horizontal_splitter)

        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())