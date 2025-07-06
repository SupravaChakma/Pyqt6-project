import sys
import sqlite3 as sqlite

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QTableView, QVBoxLayout,
    QWidget,  QToolBar, QSizePolicy, QPushButton, QAbstractItemView
    )
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFileSystemModel
from PyQt6.QtCore import Qt, QDir


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)
        
        # Initialize components
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()
        
        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        
        # Add a status bar as footer
        self.status = self.statusBar()
        self.status.showMessage("This is the footer text.")
        
        # Begining of Left Panel
        
        # Create container widget
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
         # Tree View
        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        
        
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        left_layout.addWidget(self.tree)
        
        # Initialize model and load data
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        self.load_data()
        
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

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        #self.exit_action.setShortcut("Ctrl+Q")
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
        #self.execute_action.triggered.connect(self._init_table_model)
        #self.execute_action.triggered.connect(self.execute_sql)
        
    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&About")
        #about_menu.addAction(self.about_action)

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        
        # Add spacers to center the exit button
        left_spacer = QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        toolbar.addWidget(left_spacer)
        
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
                
        toolbar.addWidget(right_spacer)
        
        self.addToolBar(toolbar)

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
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Query area...")
        vertical_splitter.addWidget(text_edit)

        # Bottom - Table View
        table_view = QTableView()
        vertical_splitter.addWidget(table_view)

        layout.addWidget(vertical_splitter)

        tab_index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        
        self.tab_widget.setCurrentIndex(tab_index)
       
        
        # Set initial splitter proportions
        vertical_splitter.setSizes([300, 300])

    def close_tab(self, index):
        """Close tab with protection for last tab"""
        
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)
        

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])
        
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        
        # Load categories
        c.execute("SELECT * FROM categories")
        categories = c.fetchall()
        
        for cat in categories:
            cat_item = QStandardItem(cat[1])
            cat_item.setData(cat[0], Qt.ItemDataRole.UserRole)
            
            # Load subcategories
            c.execute("SELECT * FROM subcategories WHERE category_id=?", (cat[0],))
            subcats = c.fetchall()
            
            for subcat in subcats:
                subcat_item = QStandardItem(subcat[1])
                subcat_item.setData(subcat[0], Qt.ItemDataRole.UserRole)
                
                # Load items
                c.execute("SELECT * FROM items WHERE subcategory_id=?", (subcat[0],))
                items = c.fetchall()
                
                for item in items:
                    item_item = QStandardItem(item[1])
                    item_item.setData(item[0], Qt.ItemDataRole.UserRole)
                    subcat_item.appendRow(item_item)
                
                cat_item.appendRow(subcat_item)
            
            self.model.appendRow(cat_item)
        
        conn.close()
       

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
