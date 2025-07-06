import sys
import os
import psycopg2
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget, QStatusBar, QToolBar, QSizePolicy, QPushButton, QInputDialog, QMessageBox, QMenu, QAbstractItemView
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFileSystemModel
from PyQt6.QtCore import Qt, QDir, QModelIndex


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
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # --- Left Panel ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Top-Left: Object Explorer Tree View
        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.clicked.connect(self.item_clicked)
        self.tree.doubleClicked.connect(self.item_double_clicked)
        self.tree.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)

        # Initialize model and load data
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        self.load_data()

        # Vertical splitter for left panel
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(self.tree)

        # Bottom-Left: PostgreSQL Schema View
        self.pg_schema_tree = QTreeView()
        self.pg_schema_model = QStandardItemModel()
        self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])
        self.pg_schema_tree.setModel(self.pg_schema_model)
        vertical_splitter.addWidget(self.pg_schema_tree)

        left_layout.addWidget(vertical_splitter)
        vertical_splitter.setSizes([240, 360])
        main_splitter.addWidget(left_panel)

        # --- Right Panel ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)

        main_splitter.addWidget(self.tab_widget)
        self.add_tab()

        # Set initial splitter proportions
        main_splitter.setSizes([250, 750])

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"), "Exit", self)
        self.exit_action.triggered.connect(self.close)

        self.execute_action = QAction(
            QIcon("assets/execute_icon.png"), "Execute", self)
        self.execute_action.triggered.connect(self.execute_query)

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)

        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)

        about_menu = menubar.addMenu("&About")

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        left_spacer = QWidget()
        left_spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        toolbar.addWidget(left_spacer)
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        toolbar.addWidget(right_spacer)
        self.addToolBar(toolbar)

    def add_tab(self):
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        db_combo_box = QComboBox()
        db_combo_box.setObjectName("db_combo_box")
        layout.addWidget(db_combo_box)
        self.load_joined_items(db_combo_box)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        vertical_splitter.addWidget(text_edit)

        table_view = QTableView()
        table_view.setObjectName("result_table")
        vertical_splitter.addWidget(table_view)

        vertical_splitter.setSizes([300, 300])
        layout.addWidget(vertical_splitter)
        tab_content.setLayout(layout)

        index = self.tab_widget.addTab(
            tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        self.tab_widget.setCurrentIndex(index)
        self.renumber_tabs()

    def close_tab(self, index):
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
            self.renumber_tabs()
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)

    def renumber_tabs(self):
        for i in range(self.tab_widget.count()):
            self.tab_widget.setTabText(i, f"Worksheet {i + 1}")

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])
        conn = sqlite.connect('hierarchy5.db')
        c = conn.cursor()

        c.execute("SELECT id, name FROM categories")
        categories = c.fetchall()

        for cat_id, cat_name in categories:
            cat_item = QStandardItem(cat_name)
            cat_item.setData(cat_id, Qt.ItemDataRole.UserRole + 1)

            c.execute(
                "SELECT id, name FROM subcategories WHERE category_id=?", (cat_id,))
            subcats = c.fetchall()

            for subcat_id, subcat_name in subcats:
                subcat_item = QStandardItem(subcat_name)
                subcat_item.setData(subcat_id, Qt.ItemDataRole.UserRole + 1)

                c.execute("""
                    SELECT id, name, host, "database", "user", password, port, db_path
                    FROM items WHERE subcategory_id=?
                """, (subcat_id,))
                items = c.fetchall()

                for item_row in items:
                    item_id, name, host, db, user, pwd, port, db_path = item_row
                    item_item = QStandardItem(name)

                    conn_data = {
                        "id": item_id, "name": name, "host": host,
                        "database": db, "user": user, "password": pwd,
                        "port": port, "db_path": db_path
                    }
                    item_item.setData(conn_data, Qt.ItemDataRole.UserRole)
                    subcat_item.appendRow(item_item)

                cat_item.appendRow(subcat_item)
            self.model.appendRow(cat_item)
        conn.close()

    def item_clicked(self, index):
        """
        MODIFIED: Restored combo box synchronization and maintains direct schema loading.
        """
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)

        # Clear the schema view first
        self.pg_schema_model.clear()
        self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])

        if depth == 3:
            # Get data directly from the clicked tree item
            conn_data_from_tree = item.data(Qt.ItemDataRole.UserRole)

            # 1. Load schema if it's a PG connection
            if conn_data_from_tree and conn_data_from_tree.get("host"):
                self.load_postgres_schema(conn_data_from_tree)
                self.status.showMessage(
                    f"Selected: {conn_data_from_tree.get('name')}", 3000)
            else:
                self.status.showMessage(
                    "Selected item is not a PostgreSQL connection.", 3000)

            # 2. Synchronize the combo box in the current tab
            current_tab = self.tab_widget.currentWidget()
            if current_tab:
                combo_box = current_tab.findChild(QComboBox, "db_combo_box")
                if combo_box and conn_data_from_tree:
                    # Iterate through the combo box to find the matching connection data
                    for i in range(combo_box.count()):
                        conn_data_from_box = combo_box.itemData(
                            i, Qt.ItemDataRole.UserRole)
                        # Compare the unique IDs to find the correct item
                        if conn_data_from_box and conn_data_from_box.get('id') == conn_data_from_tree.get('id'):
                            combo_box.setCurrentIndex(i)
                            break

    def item_double_clicked(self, index: QModelIndex):
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        if depth == 3:
            print(f"Double-clicked on: {item.text()}")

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

        if depth == 1:
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)
            delete = QAction("Delete Category", self)
            delete.triggered.connect(lambda: self.delete_category(item))
            menu.addAction(delete)
        elif depth == 2:
            add_item = QAction("New Connection", self)
            add_item.triggered.connect(lambda: self.add_item(item))
            menu.addAction(add_item)
            delete = QAction("Delete Group", self)
            delete.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete)
        elif depth == 3:
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def add_category(self):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.load_data()

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            parent_id = parent_item.data(Qt.ItemDataRole.UserRole + 1)
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            c.execute(
                "INSERT INTO subcategories (name, category_id) VALUES (?, ?)", (name, parent_id))
            conn.commit()
            conn.close()
            self.load_data()

    def add_item(self, parent_item):
        name, ok = QInputDialog.getText(
            self, "New Connection", "Connection Name:")
        if ok and name:
            parent_id = parent_item.data(Qt.ItemDataRole.UserRole + 1)
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            c.execute(
                "INSERT INTO items (name, subcategory_id) VALUES (?, ?)", (name, parent_id))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_category(self, item):
        reply = QMessageBox.question(self, "Delete Category", "This will delete all Groups and Connections! Continue?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            cat_id = item.data(Qt.ItemDataRole.UserRole + 1)
            c.execute("DELETE FROM subcategories WHERE category_id=?", (cat_id,))
            c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_subcategory(self, item):
        reply = QMessageBox.question(self, "Delete Group", "This will delete all Connections! Continue?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole + 1)
            c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
            c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_item(self, item):
        conn = sqlite.connect('hierarchy5.db')
        c = conn.cursor()
        item_data = item.data(Qt.ItemDataRole.UserRole)
        item_id = item_data['id']
        c.execute("DELETE FROM items WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self.load_data()

    def execute_query(self):
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        table_view = current_tab.findChild(QTableView, "result_table")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")

        query = query_editor.toPlainText().strip()
        if not db_combo_box.currentText() or not query:
            self.status.showMessage("Database or query is empty", 3000)
            return

        try:
            index = db_combo_box.currentIndex()
            conn_data = db_combo_box.itemData(index, Qt.ItemDataRole.UserRole)

            if not conn_data:
                QMessageBox.warning(self, "Missing Info",
                                    "Incomplete connection information.")
                return

            if "db_path" in conn_data and conn_data["db_path"]:
                conn = sqlite.connect(conn_data["db_path"])
            else:  # PostgreSQL
                if any(v is None for v in [conn_data.get("host"), conn_data.get("database"), conn_data.get("user"), conn_data.get("password"), conn_data.get("port")]):
                    QMessageBox.warning(
                        self, "Missing Info", "Incomplete PostgreSQL connection details.")
                    return
                conn = psycopg2.connect(
                    host=conn_data["host"], database=conn_data["database"],
                    user=conn_data["user"], password=conn_data["password"],
                    port=int(conn_data["port"])
                )

            cursor = conn.cursor()
            cursor.execute(query)

            if query.lower().strip().startswith("select"):
                results = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                model = QStandardItemModel()
                model.setHorizontalHeaderLabels(columns)
                for row in results:
                    model.appendRow([QStandardItem(str(cell)) for cell in row])
                table_view.setModel(model)
            else:
                conn.commit()
            conn.close()
            self.status.showMessage("Query executed successfully", 3000)

        except Exception as e:
            self.status.showMessage(f"Error: {e}", 5000)
            QMessageBox.critical(self, "Query Execution Error",
                                 f"An error occurred:\n\n{e}")

    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy5.db")
            cursor = conn.cursor()
            combo_box.clear()

            # Query now includes the item ID for robust matching
            cursor.execute("""
                SELECT c.name, sc.name, i.id, i.name, i.host, i.database, i.user, i.password, i.port
                FROM categories c
                JOIN subcategories sc ON sc.category_id = c.id
                JOIN items i ON i.subcategory_id = sc.id
                WHERE i.host IS NOT NULL AND i.host != ''
            """)
            rows = cursor.fetchall()
            for row in rows:
                cat_name, subcat_name, item_id, item_name, host, db, user, pwd, port = row
                visible_text = f"{cat_name} -> {subcat_name} -> {item_name}"
                conn_data = {
                    "id": item_id, "name": item_name, "host": host, "database": db,
                    "user": user, "password": pwd, "port": port, "db_path": None
                }
                combo_box.addItem(visible_text)
                combo_box.setItemData(
                    combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)

            cursor.execute(
                "SELECT id, name, db_path FROM items WHERE db_path IS NOT NULL AND db_path != ''")
            sqlite_rows = cursor.fetchall()
            for item_id, name, path in sqlite_rows:
                visible_text = f"SQLite -> {name}"
                conn_data = {"id": item_id, "name": name,
                             "db_path": path, "host": None}
                combo_box.addItem(visible_text)
                combo_box.setItemData(
                    combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)

            conn.close()
            self.status.showMessage(
                f"Loaded {combo_box.count()} connections", 3000)
        except Exception as e:
            self.status.showMessage(f"Error loading connections: {e}", 4000)

    def load_postgres_schema(self, conn_data):
        """
        MODIFIED: SQL query now shows all relevant schemas, not just 'public'.
        """
        try:
            if not all(conn_data.get(k) for k in ["host", "database", "user", "password", "port"]):
                self.status.showMessage(
                    "Incomplete connection details for schema loading.", 4000)
                return

            self.pg_schema_model.clear()
            self.pg_schema_model.setHorizontalHeaderLabels(["Loading..."])

            conn = psycopg2.connect(
                host=conn_data["host"], database=conn_data["database"],
                user=conn_data["user"], password=conn_data["password"],
                port=int(conn_data["port"])
            )
            cursor = conn.cursor()

            # 1. Get all user-visible schemas, excluding low-level system ones.
            cursor.execute("""
                SELECT schema_name FROM information_schema.schemata
                WHERE schema_name NOT IN ('pg_catalog', 'pg_toast')
                  AND schema_name NOT LIKE 'pg_temp_%'
                  AND schema_name NOT LIKE 'pg_toast_temp_%'
                ORDER BY schema_name;
            """)
            schemas = cursor.fetchall()

            self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])

            # 2. For each schema, get its tables
            for (schema_name,) in schemas:
                schema_item = QStandardItem(schema_name)
                schema_item.setEditable(False)

                cursor.execute("""
                    SELECT table_name FROM information_schema.tables
                    WHERE table_schema = %s ORDER BY table_name;
                """, (schema_name,))
                tables = cursor.fetchall()

                # 3. For each table, get its columns
                for (table_name,) in tables:
                    table_item = QStandardItem(table_name)
                    table_item.setEditable(False)

                    cursor.execute("""
                        SELECT column_name, data_type FROM information_schema.columns
                        WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position
                    """, (schema_name, table_name))
                    columns = cursor.fetchall()

                    for col_name, data_type in columns:
                        col_item = QStandardItem(f"{col_name} ({data_type})")
                        col_item.setEditable(False)
                        table_item.appendRow(col_item)

                    schema_item.appendRow(table_item)

                self.pg_schema_model.appendRow(schema_item)

            conn.close()
            self.status.showMessage("PostgreSQL schema loaded", 3000)
        except Exception as e:
            self.pg_schema_model.clear()
            self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])
            self.status.showMessage(f"Failed to load schema: {e}", 5000)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
