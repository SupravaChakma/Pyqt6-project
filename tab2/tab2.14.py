import sys
import sqlite3
import psycopg2
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget, QSplitter,
    QLineEdit, QTextEdit, QTableView, QVBoxLayout, QWidget, QToolBar,
    QSizePolicy, QPushButton, QMessageBox, QMenu
)
from PyQt6.QtGui import QIcon, QStandardItemModel, QStandardItem, QAction

from PyQt6.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)

        # Initialize components
        self._create_actions()
        self._create_toolbar()

        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        # Left Panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)

        self.tree.clicked.connect(self.item_clicked)
        self.tree.doubleClicked.connect(self.item_double_clicked)
        
        self.tree.setSelectionMode(QTreeView.SelectionMode.SingleSelection)
        left_layout.addWidget(self.tree)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])
        self.tree.setModel(self.model)

        main_splitter.addWidget(left_panel)

        # Right Panel - Tab Widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)

        main_splitter.addWidget(self.tab_widget)
        self.add_tab()

        main_splitter.setSizes([300, 700])
        self.load_sqlite_data()
        self.load_postgresql_data()

    def _create_actions(self):
        self.exit_action = QAction(QIcon(), "Exit", self)
        self.exit_action.triggered.connect(self.close)

    def _create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(spacer)

        toolbar.addAction(self.exit_action)
        self.addToolBar(toolbar)

    def add_tab(self):
        tab_content = QWidget()
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        query_input = QLineEdit("[Selected Connection]")
        layout.addWidget(query_input)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Query area...")
        vertical_splitter.addWidget(text_edit)

        table_view = QTableView()
        vertical_splitter.addWidget(table_view)

        layout.addWidget(vertical_splitter)
        tab_index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        self.tab_widget.setCurrentIndex(tab_index)

        vertical_splitter.setSizes([300, 300])

    def close_tab(self, index):
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            QMessageBox.warning(self, "Warning", "Cannot close the last tab.")

    def load_sqlite_data(self):
        try:
            conn = sqlite3.connect('hierarchy.db')
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM categories")
            for row in cursor.fetchall():
                item = QStandardItem(row[1])
                item.setData(row[0], Qt.ItemDataRole.UserRole)
                self.model.appendRow(item)
            conn.close()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "SQLite Error", str(e))

    def load_postgresql_data(self):
        try:
            conn = psycopg2.connect(
                host="pg-arcng-surajchakma-arc.a.aivencloud.com",
                port=16884,
                dbname="test_database",
                user="dbc",
                password="dbc"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM studentdata")
            for row in cursor.fetchall():
                item = QStandardItem(row[1])
                item.setData(row[0], Qt.ItemDataRole.UserRole)
                self.model.appendRow(item)
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "PostgreSQL Error", str(e))

    def show_context_menu(self, pos):
        index = self.tree.indexAt(pos)
        if not index.isValid():
            return

        item = self.model.itemFromIndex(index)
        menu = QMenu()
        
        delete_action = QAction("Delete", self)
        delete_action.triggered.connect(lambda: self.delete_item(item))
        menu.addAction(delete_action)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def delete_item(self, item):
        QMessageBox.information(self, "Info", f"Delete requested for: {item.text()}")

    def item_clicked(self, index):
        item = self.model.itemFromIndex(index)
        QMessageBox.information(self, "Item Clicked", f"Clicked on: {item.text()}")

    def item_double_clicked(self, index):
        item = self.model.itemFromIndex(index)
        QMessageBox.information(self, "Item Double-Clicked", f"Double-clicked on: {item.text()}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())