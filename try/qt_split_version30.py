import sys
import os
import psycopg2
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget, QStatusBar, QToolBar, QFileDialog,
    QSizePolicy, QPushButton, QInputDialog, QMessageBox, QMenu, QAbstractItemView, QDialog, QFormLayout, QHBoxLayout
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFileSystemModel
from PyQt6.QtCore import Qt, QDir, QModelIndex


class PostgresConnectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New PostgreSQL Connection")

        self.name_input = QLineEdit()
        self.host_input = QLineEdit()
        self.port_input = QLineEdit()
        self.db_input = QLineEdit()
        self.user_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Connection Name:", self.name_input)
        form.addRow("Host:", self.host_input)
        form.addRow("Port:", self.port_input)
        form.addRow("Database:", self.db_input)
        form.addRow("User:", self.user_input)
        form.addRow("Password:", self.password_input)
        # Button
        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self.test_connection)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save_connection)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_connection)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.test_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def test_connection(self):
        try:
            conn = psycopg2.connect(
                host=self.host_input.text(),
                port=int(self.port_input.text()),
                database=self.db_input.text(),
                user=self.user_input.text(),
                password=self.password_input.text()
            )
            conn.close()
            QMessageBox.information(self, "Success", "Connection successful!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to connect:\n{e}")

    def save_connection(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Missing Info",
                                "Connection name is required.")
            return
        self.accept()

    def cancel_connection(self, layout):
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        layout.addWidget(self.cancel_btn)

    def get_data(self):
        return {
            "name": self.name_input.text(),
            "host": self.host_input.text(),
            "port": self.port_input.text(),
            "database": self.db_input.text(),
            "user": self.user_input.text(),
            "password": self.password_input.text()
        }


class SQLiteConnectionDialog(QDialog):
    def __init__(self, parent=None, conn_data=None):
        super().__init__(parent)
        self.conn_data = conn_data
        is_editing = self.conn_data is not None

        if is_editing:
            self.setWindowTitle("Edit SQLite Connection")
        else:
            self.setWindowTitle("New SQLite Connection")

        # Input fields
        self.name_input = QLineEdit()
        self.path_input = QLineEdit()

        # Layout for form fields
        form = QFormLayout()
        form.addRow("Connection Name:", self.name_input)
        form.addRow("Database Path:", self.path_input)

        # Buttons
        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_file)

        self.create_btn = QPushButton("Create New DB")
        self.create_btn.clicked.connect(self.create_new_db)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.browse_btn)
        path_layout.addWidget(self.create_btn)
        form.addRow("", path_layout)

        # Populate fields if editing
        if is_editing:
            self.name_input.setText(self.conn_data.get("name", ""))
            self.path_input.setText(self.conn_data.get("db_path", ""))

        self.save_btn = QPushButton("Update" if is_editing else "Save")
        self.save_btn.clicked.connect(self.save_connection)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.cancel_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)

        # Main layout
        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select SQLite DB", "", "SQLite Database (*.db *.sqlite *.sqlite3)")
        if file_path:
            self.path_input.setText(file_path)

    def create_new_db(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Create New SQLite DB", "", "SQLite Database (*.db *.sqlite *.sqlite3)")
        if file_path:
            try:
                conn = sqlite.connect(file_path)
                conn.close()
                self.path_input.setText(file_path)
                QMessageBox.information(
                    self, "Success", f"Database created successfully at:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Could not create database:\n{e}")

    def save_connection(self):
        if not self.name_input.text().strip() or not self.path_input.text().strip():
            QMessageBox.warning(self, "Missing Info",
                                "Both fields are required.")
            return
        self.accept()

    def get_data(self):
        return {
            "name": self.name_input.text(),
            "db_path": self.path_input.text(),
            "id": self.conn_data.get("id") if self.conn_data else None
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)

        # Initialize components
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()
        # self.load_items_into_combobox()

        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        # Add a status bar as footer
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        # self.status.showMessage("App Loaded", 3000)
        # Begining of Left Panel

        # Create container widget
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Tree View
        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)

        # Connect the doubleClicked signal
        self.tree.clicked.connect(self.item_clicked)
        # Connect the doubleClicked signal
        self.tree.doubleClicked.connect(self.item_double_clicked)

        self.tree.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        left_layout.addWidget(self.tree)

        # Buttons
        # self.add_category_btn = QPushButton("Add Category")
        # self.add_category_btn.clicked.connect(self.add_category)
        # left_layout.addWidget(self.add_category_btn)

        # left_panel.setLayout(left_layout)

        # Initialize model and load data
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        self.load_data()

        # Vertical splitter
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        vertical_splitter.addWidget(self.tree)

        # Bottom-Left: PostgreSQL Schema View
        self.pg_schema_tree = QTreeView()
        self.pg_schema_model = QStandardItemModel()
        self.pg_schema_model.setHorizontalHeaderLabels(["PostgreSQL Schema"])
        self.pg_schema_tree.setModel(self.pg_schema_model)
        vertical_splitter.addWidget(self.pg_schema_tree)

        # vertical_splitter.addWidget(self.schema_tree)

        left_layout.addWidget(vertical_splitter)

        # Set initial splitter proportions
        vertical_splitter.setSizes([240, 360])

        main_splitter.addWidget(left_panel)
        # End of Left Panel

        # Right Panel - Tab Widget with "New" button
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        # self.load_items_into_combobox("combo_box")

        # Add "New" button to tab bar
        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)

        main_splitter.addWidget(self.tab_widget)
        self.add_tab()  # Initial tab
        # self.load_database_files("combo_box")

        # self.load_items_into_combobox()

        # Set initial splitter proportions
        main_splitter.setSizes([250, 750])

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"), "Exit", self)
        # self.exit_action.setShortcut("Ctrl+Q")
        self.exit_action.triggered.connect(self.close)

        self.execute_action = QAction(
            QIcon("assets/execute_icon.png"), "Execute", self)
        # self.execute_action.triggered.connect(self._init_table_model)
        self.execute_action.triggered.connect(self.execute_query)

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)

        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)

        about_menu = menubar.addMenu("&About")
        # about_menu.addAction(self.about_action)

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")

        # Add spacers to center the exit button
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
        self.load_joined_items(db_combo_box)  # use joined hierarchy loader
        # self.schema_tree.expanded.connect(self.load_tables_for_schema)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        #  text_edit
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        db_path = "hierarchy.db"

        vertical_splitter.addWidget(text_edit)

        #  table_view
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
        """Close tab with protection for last tab"""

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
        conn = sqlite.connect('hierarchy.db')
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
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)

        self.pg_schema_model.clear()
        self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])

        if depth == 3:
            conn_data = item.data(Qt.ItemDataRole.UserRole)

            if conn_data and conn_data.get("host"):
                self.load_postgres_schema(conn_data)
                self.status.showMessage(
                    f"Loading schema for {conn_data.get('name')}...", 3000)
            else:
                self.status.showMessage(
                    "Selected item is not a PostgreSQL connection.", 3000)

            selected_name = item.text()
            current_tab = self.tab_widget.currentWidget()
            if current_tab:
                combo_box = current_tab.findChild(QComboBox, "db_combo_box")
                if combo_box:
                    full_text_to_find = ""
                    parent_subcat = item.parent()
                    if parent_subcat:
                        parent_cat = parent_subcat.parent()
                        if parent_cat:
                            full_text_to_find = f"{parent_cat.text()} -> {parent_subcat.text()} -> {item.text()}"

                    item_index = combo_box.findText(full_text_to_find)
                    if item_index != -1:
                        combo_box.setCurrentIndex(item_index)

    def item_double_clicked(self, index: QModelIndex):
        # item_text = index.data(Qt.ItemDataRole.DisplayRole)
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

        if depth == 1:  # Category
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)
        elif depth == 2:  # Subcategory
            add_item = QAction("New Connection", self)
            add_item.triggered.connect(lambda: self.add_item(item))
            menu.addAction(add_item)
        elif depth == 3:  # Item
            conn_data = item.data(Qt.ItemDataRole.UserRole)
            # It's an SQLite connection
            if conn_data and conn_data.get("db_path"):
                edit_action = QAction("Edit Connection", self)
                edit_action.triggered.connect(lambda: self.edit_item(item))
                menu.addAction(edit_action)

            delete_action = QAction("Delete Connection", self)
            delete_action.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete_action)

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
        db_type, ok = QInputDialog.getItem(self, "Select Database Type", "Choose a database type:", [
                                           "PostgreSQL", "SQLite"], 0, False)
        if not ok:
            return

        subcat_id = parent_item.data(Qt.ItemDataRole.UserRole + 1)

        if db_type == "PostgreSQL":
            dialog = PostgresConnectionDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                try:
                    conn = sqlite.connect("hierarchy.db")
                    c = conn.cursor()
                    c.execute("""
                        INSERT INTO items (name, subcategory_id, host, "database", "user", password, port)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (data["name"], subcat_id, data["host"], data["database"], data["user"], data["password"], data["port"]))
                    conn.commit()
                    conn.close()
                    self.load_data()
                except Exception as e:
                    QMessageBox.critical(
                        self, "Error", f"Failed to save PostgreSQL connection:\n{e}")
        elif db_type == "SQLite":
            dialog = SQLiteConnectionDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                try:
                    conn = sqlite.connect("hierarchy.db")
                    c = conn.cursor()
                    c.execute("""
                        INSERT INTO items (name, subcategory_id, db_path) VALUES (?, ?, ?)
                    """, (data["name"], subcat_id, data["db_path"]))
                    conn.commit()
                    conn.close()
                    self.load_data()
                except Exception as e:
                    QMessageBox.critical(
                        self, "Error", f"Failed to save SQLite connection:\n{e}")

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

    def edit_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)

        # This part handles editing for SQLite connections
        if conn_data and conn_data.get("db_path"):
            dialog = SQLiteConnectionDialog(self, conn_data=conn_data)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                new_data = dialog.get_data()
                try:
                    conn = sqlite.connect("hierarchy.db")
                    c = conn.cursor()
                    c.execute("""
                        UPDATE items SET name = ?, db_path = ? WHERE id = ?
                    """, (new_data["name"], new_data["db_path"], new_data["id"]))
                    conn.commit()
                    conn.close()
                    self.load_data()
                    self.status.showMessage("SQLite connection updated.", 3000)
                except Exception as e:
                    QMessageBox.critical(
                        self, "Error", f"Failed to update SQLite connection:\n{e}")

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

    # def delete_item(self, item):
    #     conn = sqlite.connect('hierarchy.db')
    #     c = conn.cursor()
    #     item_id = item.data(Qt.ItemDataRole.UserRole)

    #     c.execute("DELETE FROM items WHERE id=?", (item_id,))
    #     conn.commit()
    #     conn.close()
    #     self.load_data()
    def delete_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        item_id = conn_data.get("id")

        reply = QMessageBox.question(self, "Delete Connection", "Are you sure you want to delete this connection?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            try:
                conn = sqlite.connect("hierarchy.db")
                c = conn.cursor()
                c.execute("DELETE FROM items WHERE id = ?", (item_id,))
                conn.commit()
                conn.close()
                self.load_data()
                self.status.showMessage("Connection deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to delete item:\n{e}")

    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy.db")
            cursor = conn.cursor()

            cursor.execute("""
            SELECT 
                c.name, sc.name, i.name,
                i.host, i.database, i.user, i.password, i.port
            FROM categories c
            JOIN subcategories sc ON sc.category_id = c.id
            JOIN items i ON i.subcategory_id = sc.id
            """)

            rows = cursor.fetchall()
            combo_box.clear()

            for row in rows:
                visible_text = f"{row[0]} -> {row[1]} -> {row[2]}"
                conn_data = {
                    "host": row[3],
                    "database": row[4],
                    "user": row[5],
                    "password": row[6],
                    "port": row[7]
                }

                combo_box.addItem(visible_text)
                combo_box.setItemData(
                    combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)
             # Load SQLite connections
            cursor.execute("SELECT name, db_path FROM items")

            sqlite_rows = cursor.fetchall()
            for name, path in sqlite_rows:
                visible_text = f"SQLite -> {name} -> {path}"
                conn_data = {"db_path": "hierarchy.db"}
                combo_box.addItem(visible_text)
                combo_box.setItemData(
                    combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)
            conn.close()
            self.status.showMessage(f"Loaded {len(rows)} items", 3000)

        except Exception as e:
            self.status.showMessage(f"Error loading joined items: {e}", 4000)

    def execute_query(self):
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        table_view = current_tab.findChild(QTableView, "result_table")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")

        selected_text = db_combo_box.currentText().strip()
        query = query_editor.toPlainText().strip()

        if not selected_text or not query:
            self.status.showMessage("Database or query is empty", 3000)
            return

        try:
            index = db_combo_box.currentIndex()
            conn_data = db_combo_box.itemData(index, Qt.ItemDataRole.UserRole)

            if not conn_data or any(v is None for v in conn_data.values()):
                QMessageBox.warning(self, "Missing Info",
                                    "Incomplete connection information.")
                return

            # Determine database type
            if "db_path" in conn_data:
                conn = sqlite.connect(conn_data["db_path"])
                cursor = conn.cursor()
            else:
                conn = psycopg2.connect(
                    host=conn_data["host"],
                    database=conn_data["database"],
                    user=conn_data["user"],
                    password=conn_data["password"],
                    port=int(conn_data["port"])
                )
                cursor = conn.cursor()
                # cursor.execute("SET search_path TO lima;")

            cursor.execute(query)

            if query.lower().startswith("select"):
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
            print("Error executing query:", e)
            self.status.showMessage(f"Error: {e}", 5000)

            if "no such table" in str(e).lower() or "does not exist" in str(e).lower():
                QMessageBox.critical(
                    self,
                    "Table Error",
                    f"Table not found or invalid:\n\n{e}"
                )
            else:
                QMessageBox.critical(
                    self,
                    "Query Execution Error",
                    f"An error occurred while executing your SQL:\n\n{e}"
                )

    def load_postgres_schema(self, conn_data):
        try:
            self.pg_schema_model.clear()
            self.pg_schema_model.setHorizontalHeaderLabels(["Schemas"])

            self.pg_conn = psycopg2.connect(
                host=conn_data["host"],
                database=conn_data["database"],
                user=conn_data["user"],
                password=conn_data["password"],
                port=int(conn_data["port"])
            )
            cursor = self.pg_conn.cursor()

            cursor.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            ORDER BY schema_name;
        """)
            schemas = cursor.fetchall()

            for (schema_name,) in schemas:
                schema_item = QStandardItem(schema_name)
                schema_item.setEditable(False)
                schema_item.setData(schema_name, Qt.ItemDataRole.UserRole)
                schema_item.appendRow(QStandardItem(
                    "Loading..."))  # dummy for expansion
                self.pg_schema_model.appendRow(schema_item)

            self.pg_schema_tree.expandAll()
            self.pg_schema_tree.expanded.connect(self.load_tables_on_expand)
            # Manually trigger schema expansion logic
            for row in range(self.pg_schema_model.rowCount()):
                schema_index = self.pg_schema_model.index(row, 0)
                self.load_tables_on_expand(schema_index)

                self.pg_schema_tree.expandAll()
                self.status.showMessage("Schemas loaded with tables", 3000)

        except Exception as e:
            self.status.showMessage(f"Error loading schemas: {e}", 5000)

    def load_tables_on_expand(self, index: QModelIndex):
        item = self.pg_schema_model.itemFromIndex(index)
        if not item or (item.rowCount() > 0 and item.child(0).text() != "Loading..."):
            return

        item.removeRows(0, item.rowCount())  # remove "Loading..."

        schema_name = item.data(Qt.ItemDataRole.UserRole)

        try:
            cursor = self.pg_conn.cursor()
            cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
            ORDER BY table_name;
        """, (schema_name,))
            tables = cursor.fetchall()

            for (table_name,) in tables:
                table_item = QStandardItem(table_name)
                table_item.setEditable(False)

                cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position;
            """, (schema_name, table_name))
                columns = cursor.fetchall()

                for col_name, data_type in columns:
                    col_item = QStandardItem(f"{col_name} ({data_type})")
                    col_item.setEditable(False)
                    table_item.appendRow(col_item)

                item.appendRow(table_item)

            self.status.showMessage(
                f"Loaded tables for schema '{schema_name}'", 3000)
        except Exception as e:
            self.status.showMessage(f"Error expanding schema: {e}", 5000)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
