import sys
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QWidget, QVBoxLayout,
    QPushButton, QInputDialog, QMessageBox, QMenu, QAbstractItemView
)
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QAction
from PyQt6.QtCore import Qt, QModelIndex

# Database setup
def init_db():
    conn = sqlite.connect('hierarchy.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS categories
                 (id INTEGER PRIMARY KEY, name TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS subcategories
                 (id INTEGER PRIMARY KEY, name TEXT, category_id INTEGER,
                  FOREIGN KEY(category_id) REFERENCES categories(id))''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS items
                 (id INTEGER PRIMARY KEY, name TEXT, subcategory_id INTEGER,
                  FOREIGN KEY(subcategory_id) REFERENCES subcategories(id))''')
    conn.commit()
    conn.close()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("3-Level TreeView with SQLite CRUD")
        self.setGeometry(100, 100, 800, 600)
        
        # Create UI
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        
        # Tree View
        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        
        # Connect the doubleClicked signal
        self.tree.clicked.connect(self.item_clicked)
        # Connect the doubleClicked signal
        self.tree.doubleClicked.connect(self.item_double_clicked)
        
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.tree)
        
        # Buttons
        self.add_category_btn = QPushButton("Add Category")
        self.add_category_btn.clicked.connect(self.add_category)
        layout.addWidget(self.add_category_btn)
        
        central_widget.setLayout(layout)
        
        # Initialize model and load data
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        self.load_data()

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(['Name'])
        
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
        #self.tree.expandAll()

    def item_clicked(self, index: QModelIndex):
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        
        if depth == 3:
            print(f"Third-level item clicked: {item.text()}")

    def item_double_clicked(self, index: QModelIndex):
        #item_text = index.data(Qt.ItemDataRole.DisplayRole)
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        
        if depth == 3:
            print(f"Double-clicked on: {item.text()}")
            # Place your custom logic here

    def get_item_depth(self, item):
        depth = 0
        while item is not None:
            item = item.parent()
            depth += 1
        return depth

    def show_context_menu(self, pos):
        index = self.tree.indexAt(pos)
        if not index.isValid():
            return
        
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        
        menu = QMenu()
        
        if depth == 1:  # Category
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)
            
            delete = QAction("Delete Category", self)
            delete.triggered.connect(lambda: self.delete_category(item))
            menu.addAction(delete)
            
        elif depth == 2:  # Subcategory
            add_item = QAction("New Connection", self)
            add_item.triggered.connect(lambda: self.add_item(item))
            menu.addAction(add_item)
            
            delete = QAction("Delete Group", self)
            delete.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete)
            
        elif depth == 3:  # Item
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)
        
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def add_category(self):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.load_data()

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)",
                     (name, parent_item.data(Qt.ItemDataRole.UserRole)))
            conn.commit()
            conn.close()
            self.load_data()

    def add_item(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Connection", "Connection Name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            c.execute("INSERT INTO items (name, subcategory_id) VALUES (?, ?)",
                     (name, parent_item.data(Qt.ItemDataRole.UserRole)))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_category(self, item):
        reply = QMessageBox.question(
            self, "Delete Category",
            "This will delete all Groups and Connections! Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            cat_id = item.data(Qt.ItemDataRole.UserRole)
            
            # Delete associated subcategories and items
            c.execute("DELETE FROM subcategories WHERE category_id=?", (cat_id,))
            c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
            
            conn.commit()
            conn.close()
            self.load_data()

    def delete_subcategory(self, item):
        reply = QMessageBox.question(
            self, "Delete Group",
            "This will delete all Connections! Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole)
            
            c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
            c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))
            
            conn.commit()
            conn.close()
            self.load_data()

    def delete_item(self, item):
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        item_id = item.data(Qt.ItemDataRole.UserRole)
        
        c.execute("DELETE FROM items WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self.load_data()

if __name__ == "__main__":
    init_db()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
