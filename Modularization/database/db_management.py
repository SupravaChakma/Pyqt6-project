import sqlite3
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QStandardItem

DB_FILE = 'hierarchy5.db'

def load_data(model):
    model.clear()
    model.setHorizontalHeaderLabels(["Object Explorer"])
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM categories")
    categories = c.fetchall()
    for cat in categories:
        cat_item = QStandardItem(cat[1])
        cat_item.setData(cat[0], Qt.ItemDataRole.UserRole)
        c.execute("SELECT * FROM subcategories WHERE category_id=?", (cat[0],))
        subcats = c.fetchall()
        for subcat in subcats:
            subcat_item = QStandardItem(subcat[1])
            subcat_item.setData(subcat[0], Qt.ItemDataRole.UserRole)
            c.execute("SELECT * FROM items WHERE subcategory_id=?", (subcat[0],))
            items = c.fetchall()
            for item_row in items:
                item_item = QStandardItem(item_row[1])
                item_item.setData(item_row[0], Qt.ItemDataRole.UserRole)
                subcat_item.appendRow(item_item)
            cat_item.appendRow(subcat_item)
        model.appendRow(cat_item)
    conn.close()

def add_category(name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()

def add_subcategory(name, parent_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)", (name, parent_id))
    conn.commit()
    conn.close()

def add_postgres_connection(data, subcat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO items (name, subcategory_id, host, \"database\", \"user\", password, port) VALUES (?, ?, ?, ?, ?, ?, ?)",
              (data["name"], subcat_id, data["host"], data["database"], data["user"], data["password"], data["port"]))
    conn.commit()
    conn.close()

def add_sqlite_connection(data, subcat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO items (name, subcategory_id, path) VALUES (?, ?, ?)", (data["name"], subcat_id, data["path"]))
    conn.commit()
    conn.close()

def delete_category(cat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM subcategories WHERE category_id=?", (cat_id,))
    c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
    conn.commit()
    conn.close()

def delete_subcategory(subcat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
    c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))
    conn.commit()
    conn.close()

def delete_item(item_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM items WHERE id=?", (item_id,))
    conn.commit()
    conn.close()

def edit_subcategory(subcat_id, new_name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE subcategories SET name = ? WHERE id = ?", (new_name, subcat_id))
    conn.commit()
    conn.close()

def edit_sqlite_item(item_id, new_data):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE items SET name=?, path=? WHERE id=?", (new_data['name'], new_data['path'], item_id))
    conn.commit()
    conn.close()

def edit_postgres_item(item_id, new_data):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE items SET name=?, host=?, \"database\"=?, \"user\"=?, password=?, port=? WHERE id=?",
              (new_data['name'], new_data['host'], new_data['database'], new_data['user'], new_data['password'], new_data['port'], item_id))
    conn.commit()
    conn.close()

def load_joined_items():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("SELECT c.name, sc.name, i.name, i.host, i.database, i.user, i.password, i.port FROM items i JOIN subcategories sc ON i.subcategory_id = sc.id JOIN categories c ON sc.category_id = c.id WHERE i.path IS NULL OR i.path = ''")
    pg_rows = cursor.fetchall()
    
    cursor.execute("SELECT c.name, sc.name, i.name, i.path FROM items i JOIN subcategories sc ON i.subcategory_id = sc.id JOIN categories c ON sc.category_id = c.id WHERE i.path IS NOT NULL AND i.path != ''")
    sqlite_rows = cursor.fetchall()
    
    conn.close()
    return pg_rows, sqlite_rows