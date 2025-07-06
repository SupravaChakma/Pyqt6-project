import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTreeView, QTableView, QLineEdit, QMessageBox, QTextEdit, QVBoxLayout, QWidget, QMenuBar, QToolBar, QSizePolicy, QHBoxLayout
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFileSystemModel
from PyQt6.QtCore import QEvent, Qt, QAbstractTableModel

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Split Layout (Example)")
        self.setGeometry(100, 100, 800, 600)

        # Add a status bar as footer
        self.status = self.statusBar()
        #self.status.showMessage("This is the footer text.")
        
        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Panel: QTreeView
        self.tree_view = QTreeView()
        main_splitter.addWidget(self.tree_view)
        
        # Right Panel: QWidget with QVBoxLayout
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # QLineEdit at the top
        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText("Enter text here...")
        right_layout.addWidget(self.line_edit)

        # Vertical splitter for QTextEdit and QTableView
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        # Top Right: QTextEdit
        self.text_edit = QTextEdit()
        self.text_edit.setPlainText("This is the top-right QTextEdit panel.")
        vertical_splitter.addWidget(self.text_edit)

        # Bottom Right: QTableView with sample data
        self.table_view = QTableView()
        table_model = QStandardItemModel()
        table_model.setHorizontalHeaderLabels(["Name", "Age", "Occupation"])
        data = [
            ["John Doe", "30", "Developer"],
            ["Jane Smith", "28", "Designer"],
            ["Bob Johnson", "35", "Manager"]
        ]
        for row in data:
            items = [QStandardItem(item) for item in row]
            table_model.appendRow(items)
        self.table_view.setModel(table_model)
        vertical_splitter.addWidget(self.table_view)

        # Add the vertical splitter below the QLineEdit
        right_layout.addWidget(vertical_splitter)

        # Add right panel to main splitter
        main_splitter.addWidget(right_panel)

        # Set initial splitter sizes
        main_splitter.setSizes([200, 600])
        vertical_splitter.setSizes([200, 200])

        self.setCentralWidget(main_splitter)
        
        # Initialize components
        self._init_tree_model()

    def _init_tree_model(self):
        model = QStandardItemModel()
        root = model.invisibleRootItem()
        
        # Set header labels
        model.setHorizontalHeaderLabels(["Datasource Object Explorer"])
        
        # Sample database structure
        url = "https://xyz1.com"
        db_item = QStandardItem("Connections")
        db1 = QStandardItem(url)
        db2 = QStandardItem("xyz2.com")
        
        table_item = QStandardItem("Tables")
        table1 = QStandardItem("Suppliers")
        table2 = QStandardItem("Supplierssites")
        
        db_item.appendRows([db1, db2])
        table_item.appendRows([table1, table2])
        root.appendRows([db_item, table_item])
        
        self.tree_view.setModel(model)
        #self.tree_view.expandAll()
    
    def show_info(self, note):
        QMessageBox.information(self, "Note", note)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
