import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QTableView, QVBoxLayout, QWidget, QPushButton,
    )
from PyQt6.QtGui import QStandardItemModel,QStandardItem, QFileSystemModel
from PyQt6.QtCore import Qt, QDir,QAbstractTableModel

class PandasModel(QAbstractTableModel):
    def __init__(self, data):
        super().__init__()
        self._data = data
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)

        self.tree = QTreeView()
        self._init_tree_model()
        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        
        self.status = self.statusBar()
        self.status.showMessage("This is the footer text.")
        # Create container widget
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.tree)
         # Tree View
       #  self.tree = QTreeView()
       #  self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        #self.tree.customContextMenuRequested.connect(self.show_context_menu)
        
       #  self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
       #  left_layout.addWidget(self.tree)
        
       #  self.tree_model = QStandardItemModel()
       #  self.tree_model.setHorizontalHeaderLabels(['Name'])
       #  self.tree.setModel(self.tree_model)
        
        # Vertical splitter
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        
        vertical_splitter.addWidget(self.tree)
    
        self.tree_view = QTreeView()
        model = QFileSystemModel()
        model.setRootPath(QDir.rootPath())
        self.tree_view.setModel(model)
        self.tree_view.setRootIndex(model.index(QDir.homePath()))
        vertical_splitter.addWidget(self.tree_view)
        
        left_layout.addWidget(vertical_splitter)
        
        # Set initial splitter proportions
        vertical_splitter.setSizes([240, 360])
        
        main_splitter.addWidget(left_panel)
        # End of Left Panel
        
        # Right Panel - Tab Widget with "New" button
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        
        # Add "New" button to tab bar
        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)
        
        main_splitter.addWidget(self.tab_widget)
        self.add_tab()  # Initial tab

        # Set initial splitter proportions
        main_splitter.setSizes([250, 750])
    
    def _init_tree_model(self):
        model = QStandardItemModel()
        root = model.invisibleRootItem()
        
        
        db_item = QStandardItem("item")
        
        db1 = QStandardItem("item1")
        db2 = QStandardItem("item2")
        
        table_item = QStandardItem("Tables")
        table1 = QStandardItem("table1")
        table2 = QStandardItem("table2")
        
        db_item.appendRows([db1, db2])
        table_item.appendRows([table1, table2])
        root.appendRows([db_item, table_item])
        
        self.tree.setModel(model)
        self.tree.expandAll()

    def add_tab(self, title=None):
        """Create a new tab with vertical splitter"""
        # Generate default title if not provided
        if title is None:
            title = f"Worksheet {self.tab_widget.count() + 1}"

        # Create container widget
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        query_input = QLineEdit()
        query_input.setText("[Selected Connection] https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com")
        layout.addWidget(query_input)

        # Vertical splitter
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top - Text Edit
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Query area...")
        vertical_splitter.addWidget(self.text_edit)

       

        # Bottom - Table View
        self.table_view = QTableView()
        vertical_splitter.addWidget(self.table_view)

        layout.addWidget(vertical_splitter)

        tab_index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        #tab_index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.tabText(index)[10:] + 1}")
        self.tab_widget.setCurrentIndex(tab_index)
        #self.tab_widget.addTab(tab_content, "Worksheet {tab_index}")
        
        # Set initial splitter proportions
        vertical_splitter.setSizes([300, 300])

    def close_tab(self, index):
        """Close tab with protection for last tab"""
        
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)
        
    
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
