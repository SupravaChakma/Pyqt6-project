import sys
import os
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QComboBox, QTextEdit, QTableView, QVBoxLayout, QWidget, QToolBar, QSizePolicy, QPushButton, QAbstractItemView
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
        #self.tree.customContextMenuRequested.connect(self.show_context_menu)
        
        # Connect the doubleClicked signal
        #self.tree.clicked.connect(self.item_clicked)
        # Connect the doubleClicked signal
        #self.tree.doubleClicked.connect(self.item_double_clicked)
        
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
        #toolbar.addAction(self.execute1_action)
        #toolbar.addAction(self.execute2_action)
                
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

        database_combo = QComboBox()
        database_combo.setObjectName("database_combo")
        layout.addWidget(database_combo)
        self.load_database_files(database_combo)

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
        

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])
        
        conn = sqlite.connect('department.db')
        c = conn.cursor()
        
        # Load categories
        c.execute("SELECT * FROM department")
        department = c.fetchall()
        
        for dep in department:
            dep_item = QStandardItem(dep[1])
            dep_item.setData(dep[0], Qt.ItemDataRole.UserRole)
            
            # Load subcategories
            #c.execute("SELECT * FROM instructor")
            c.execute("SELECT * FROM instructor WHERE department_id=?", (dep[0],))
            instructor = c.fetchall()
            
            for inst in instructor:
                inst_item = QStandardItem(inst[1])
                inst_item.setData(inst[0], Qt.ItemDataRole.UserRole)
                
            
                
                dep_item.appendRow(inst_item)
            
            self.model.appendRow(dep_item)
        
        conn.close()
    def load_database_files(self, combo_box):
        try:
            folder = "."
            db_files = [f for f in os.listdir(folder) if f.endswith(".db")]

            combo_box.clear()
            combo_box.addItems(db_files)

            self.status.showMessage(
                f" {len(db_files)} databases loaded", 3000)
        except Exception as e:
            self.status.showMessage(f" ComboBox Load Error: {e}", 5000)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
