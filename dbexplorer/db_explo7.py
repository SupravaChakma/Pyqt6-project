import sys
import pandas as pd
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTreeView, QTableView,
    QLineEdit, QTextEdit, QVBoxLayout, QWidget, QToolBar, QSizePolicy
)
from PyQt6.QtGui import QAction, QIcon, QFileSystemModel, QStandardItemModel, QStandardItem
from PyQt6.QtCore import Qt, QDir, QAbstractTableModel


class PandasModel(QAbstractTableModel):
    def __init__(self, data):
        super().__init__()
        self._data = data

    def rowCount(self, parent=None):
        return self._data.shape[0]

    def columnCount(self, parent=None):
        return self._data.shape[1]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            value = self._data.iloc[index.row(), index.column()]
            return str(value)
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return str(self._data.columns[section])
            return str(self._data.index[section])
        return None


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Explorer - For Personal (Non-Commercial) Use Only!")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)

        self.statusBar().showMessage("Ready")

        # Initialize widgets
        self.db_tree_view = QTreeView()
        self.file_tree_view = QTreeView()
        self.query_input = QLineEdit()
        self.query_input.setText("procg.viscorp.database")
        self.query_input.setReadOnly(True)
        self.querytext_input = QTextEdit()
        self.result_table = QTableView()

        # Set up models
        self._setup_db_tree()
        self._setup_file_tree()

        # Layout
        self._setup_layout()

        # Toolbar
        self._create_toolbar()

    def _setup_db_tree(self):
        """Set up the database tree view."""
        db_model = QStandardItemModel()
        db_model.setHorizontalHeaderLabels(["Database Explorer"])
        db_root = db_model.invisibleRootItem()

        connections = QStandardItem("Connections")
        connections.appendRow(QStandardItem("procg.viscorp.database"))

        tables = QStandardItem("Tables")
        tables.appendRow(QStandardItem("books"))

        db_root.appendRow(connections)
        db_root.appendRow(tables)

        self.db_tree_view.setModel(db_model)
        self.db_tree_view.expandAll()

    def _setup_file_tree(self):
        """Set up the file system tree view."""
        file_model = QFileSystemModel()
        file_model.setRootPath(QDir.rootPath())
        self.file_tree_view.setModel(file_model)
        self.file_tree_view.setRootIndex(file_model.index(QDir.homePath()))

    def _setup_layout(self):
        """Set up the main layout with splitters."""
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        left_splitter = QSplitter(Qt.Orientation.Vertical)
        left_splitter.addWidget(self.db_tree_view)
        left_splitter.addWidget(self.file_tree_view)
        main_splitter.addWidget(left_splitter)

        
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.addWidget(self.query_input)
        right_splitter.addWidget(self.querytext_input)
        right_splitter.addWidget(self.result_table)
        main_splitter.addWidget(right_splitter)

        self.setCentralWidget(main_splitter)

    def _create_toolbar(self):
        """Create the toolbar with actions."""
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)

        execute_action = QAction(QIcon(), "Execute", self)
        execute_action.triggered.connect(self.execute_sql)
        toolbar.addAction(execute_action)

    def execute_sql(self):
        """Placeholder for SQL execution."""
        self.statusBar().showMessage("Executing SQL...")
        print("SQL execution functionality")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
