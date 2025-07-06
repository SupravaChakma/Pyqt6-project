import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QSplitter,
    QTreeView, QTableView, QLineEdit,QTextEdit,
    QVBoxLayout, QWidget
    )
        
from PyQt6.QtGui import (
    QIcon,QAction,QStandardItem,QStandardItemModel,
    QFileSystemModel
)
from PyQt6.QtCore import Qt,QDir
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Explorer")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        self.status = self.statusBar()
        self.tree_view = QTreeView()
        self.file_tree_view = QTreeView()
        self.query_input = QLineEdit()
        self.query_input.setText("Write the query")
        self.query_input.setReadOnly(True)
        self.querytext_input = QTextEdit()
        self.textEditor = QTextEdit()
        
    
        self.result_table = QTableView()
        horizontal_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_splitter = QSplitter(Qt.Orientation.Vertical)


        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.file_tree_view)
        
        left_splitter = QSplitter(Qt.Orientation.Vertical)
        left_splitter.addWidget(self.tree_view)
        left_splitter.setSizes([300,300])
        left_layout.addWidget(left_splitter)
        
        horizontal_splitter.addWidget(left_panel)
        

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

        self._create_actions()
        self._create_menu()
        self._init_tree_model()
        self._setup_file_tree()
    
    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Edit")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&View")
        about_menu.addAction(self.execute_action)
    
    def _init_tree_model(self):
        model = QStandardItemModel()
        root = model.invisibleRootItem()
        
        db_item = QStandardItem("Connections")
        
        db1 = QStandardItem("procg.viscorp.database")
        db2 = QStandardItem("procg.viscorp.database2")
        
        table_item = QStandardItem("Tables")
        table1 = QStandardItem("arm_async_task")
        table2 = QStandardItem("arm_async_task_params")
        
        db_item.appendRows([db1, db2])
        table_item.appendRows([table1, table2])
        root.appendRows([db_item, table_item])
        
        self.tree_view.setModel(model)
        self.tree_view.expandAll()

    def _setup_file_tree(self):
        """Set up the file system tree view."""
        file_model = QFileSystemModel()
        file_model.setRootPath(QDir.rootPath())
        self.file_tree_view.setModel(file_model)
        self.file_tree_view.setRootIndex(file_model.index(QDir.homePath()))

        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())