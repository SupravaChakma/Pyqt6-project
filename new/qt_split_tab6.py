import sys
import sqlite3
from PyQt6.QtWidgets import QApplication, QMainWindow, QTreeView
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from PyQt6.QtCore import Qt


class ObjectExplorer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Object Explorer Only")
        self.setGeometry(100, 100, 400, 600)

        # TreeView তৈরি
        self.tree = QTreeView()
        self.setCentralWidget(self.tree)

        # মডেল সেটআপ
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])
        self.tree.setModel(self.model)

        # ডেটা লোড
        self.load_data()

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])

        conn = sqlite3.connect('hierarchy.db')
        c = conn.cursor()

        # Load categories
        c.execute("SELECT * FROM categories")
        categories = c.fetchall()

        for cat in categories:
            cat_item = QStandardItem(cat[1])
            cat_item.setData(cat[0], Qt.ItemDataRole.UserRole)

            # Load subcategories
            c.execute(
                "SELECT * FROM subcategories WHERE category_id=?", (cat[0],))
            subcats = c.fetchall()

            for subcat in subcats:
                subcat_item = QStandardItem(subcat[1])
                subcat_item.setData(subcat[0], Qt.ItemDataRole.UserRole)

                # Load items
                c.execute(
                    "SELECT * FROM items WHERE subcategory_id=?", (subcat[0],))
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
    window = ObjectExplorer()
    window.show()
    sys.exit(app.exec())
