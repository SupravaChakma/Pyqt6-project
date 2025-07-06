import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QTextEdit, QTableView, QVBoxLayout, QWidget, QPushButton, QAbstractItemView
    )
from PyQt6.QtGui import QStandardItemModel, QFileSystemModel
from PyQt6.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)
        
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        left_layout.addWidget(self.tree)
        
        # Initialize model and load data
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        
        self.tree_view = QTreeView()
        model = QFileSystemModel()
        self.tree_view.setModel(model)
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

    def add_tab(self, title=None):
        """Create a new tab with vertical splitter"""
        # Generate default title if not provided
        if title is None:
            title = f"Worksheet {self.tab_widget.count() + 1}"

        # Create container widget
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)
        # Vertical splitter
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top - Text Edit
        text_edit = QTextEdit()
        vertical_splitter.addWidget(text_edit)

        # Bottom - Table View
        table_view = QTableView()
        vertical_splitter.addWidget(table_view)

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
