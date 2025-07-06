import sys
import os
import psycopg2
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget, QStatusBar, QToolBar, QFileDialog,
    QSizePolicy, QPushButton, QInputDialog, QMessageBox, QMenu, QAbstractItemView, QDialog, QFormLayout, QHBoxLayout,
    QStackedWidget, QLabel  # <<< ADDED
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFont, QMovie  # <<< MODIFIED
from PyQt6.QtCore import Qt, QDir, QModelIndex, QSize


class PostgresConnectionDialog(QDialog):
    def __init__(self, parent=None, is_editing=False):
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

        self.save_btn = QPushButton("Update" if is_editing else "Save")
        self.save_btn.clicked.connect(self.save_connection)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)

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

        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        # Add a status bar as footer
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # Left Panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.clicked.connect(self.item_clicked)
        self.tree.doubleClicked.connect(self.item_double_clicked)
        self.tree.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(self.tree)

        self.pg_schema_tree = QTreeView()
        self.pg_schema_model = QStandardItemModel()
        self.pg_schema_model.setHorizontalHeaderLabels(["PostgreSQL Schema"])
        self.pg_schema_tree.setModel(self.pg_schema_model)
        vertical_splitter.addWidget(self.pg_schema_tree)

        vertical_splitter.setSizes([240, 360])
        left_layout.addWidget(vertical_splitter)
        main_splitter.addWidget(left_panel)

        # Right Panel
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)
        main_splitter.addWidget(self.tab_widget)

        self.load_data()
        self.add_tab()  # Initial tab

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

        # --- <<< MODIFIED: Switched to QStackedWidget for Table and Spinner >>> ---
        # 1. Create the QStackedWidget
        stacked_widget = QStackedWidget()
        stacked_widget.setObjectName("results_stacked_widget")

        # 2. Create Page 0: The Table View
        table_view = QTableView()
        table_view.setObjectName("result_table")
        stacked_widget.addWidget(table_view)

        # 3. Create Page 1: The Spinner Overlay
        spinner_overlay_widget = QWidget()
        spinner_layout = QVBoxLayout(spinner_overlay_widget)
        spinner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spinner_movie = QMovie("assets/spinner.gif")
        spinner_movie.setScaledSize(QSize(48, 48))

        spinner_label = QLabel()
        spinner_label.setObjectName("spinner_label")  # Added object name
        spinner_label.setMovie(spinner_movie)

        loading_text_label = QLabel("Executing query...")
        font = QFont()
        font.setPointSize(10)
        loading_text_label.setFont(font)
        loading_text_label.setStyleSheet("color: #555;")

        spinner_layout.addWidget(spinner_label)
        spinner_layout.addWidget(loading_text_label)
        stacked_widget.addWidget(spinner_overlay_widget)

        # Start with the table view visible
        stacked_widget.setCurrentIndex(0)

        # Add the stacked widget to the splitter
        vertical_splitter.addWidget(stacked_widget)
        # --- End of Modification ---

        vertical_splitter.setSizes([300, 300])
        layout.addWidget(vertical_splitter)

        tab_content.setLayout(layout)
        index = self.tab_widget.addTab(
            tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        self.tab_widget.setCurrentIndex(index)
        self.renumber_tabs()

    def close_tab(self, index):
        if self.tab_widget.count() > 1:
            # Stop the movie for the tab being closed to save resources
            tab_to_close = self.tab_widget.widget(index)
            if tab_to_close:
                spinner_label = tab_to_close.findChild(QLabel, "spinner_label")
                if spinner_label and spinner_label.movie():
                    spinner_label.movie().stop()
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
        conn = sqlite.connect('hierarchy36.db')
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

    def item_double_clicked(self, index: QModelIndex):
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        if depth == 3:
            print(f"Double-clicked on: {item.text()}")

    def get_item_depth(self, item):
        depth = 0
        parent = item.parent()
        while parent is not None:
            depth += 1
            parent = parent.parent()
        return depth + 1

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

        elif depth == 2:  # Subcategory / Group
            parent_category_item = item.parent()
            if parent_category_item:
                category_name = parent_category_item.text()

                if "postgres" in category_name.lower():
                    add_pg_action = QAction(
                        "Add New PostgreSQL Connection", self)
                    add_pg_action.triggered.connect(
                        lambda: self.add_postgres_connection(item))
                    menu.addAction(add_pg_action)

                elif "sqlite" in category_name.lower():
                    add_sqlite_action = QAction(
                        "Add New SQLite Connection", self)
                    add_sqlite_action.triggered.connect(
                        lambda: self.add_sqlite_connection(item))
                    menu.addAction(add_sqlite_action)

        elif depth == 3:  # Item
            conn_data = item.data(Qt.ItemDataRole.UserRole)
            if conn_data:
                if conn_data.get("db_path"):  # SQLite
                    edit_action = QAction("Edit Connection", self)
                    edit_action.triggered.connect(lambda: self.edit_item(item))
                    menu.addAction(edit_action)

                elif conn_data.get("host"):  # PostgreSQL
                    edit_action = QAction("Edit Connection", self)
                    edit_action.triggered.connect(
                        lambda: self.edit_pg_item(item))  # <-- new method
                    menu.addAction(edit_action)

                delete_action = QAction("Delete Connection", self)
                delete_action.triggered.connect(lambda: self.delete_item(item))
                menu.addAction(delete_action)

            # delete_action = QAction("Delete Connection", self)
            # delete_action.triggered.connect(lambda: self.delete_item(item))
            # menu.addAction(delete_action)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def edit_pg_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        if not conn_data:
            return

        dialog = PostgresConnectionDialog(self)

        # Set existing data
        dialog.name_input.setText(conn_data.get("name", ""))
        dialog.host_input.setText(conn_data.get("host", ""))
        dialog.port_input.setText(str(conn_data.get("port", "")))
        dialog.db_input.setText(conn_data.get("database", ""))
        dialog.user_input.setText(conn_data.get("user", ""))
        dialog.password_input.setText(conn_data.get("password", ""))
        dialog = PostgresConnectionDialog(self, is_editing=True)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_data = dialog.get_data()
            try:
                conn = sqlite.connect("hierarchy36.db")
                c = conn.cursor()
                c.execute("""
                UPDATE items
                SET name = ?, host = ?, database = ?, user = ?, password = ?, port = ?
                WHERE id = ?
                """, (
                    new_data["name"], new_data["host"], new_data["database"],
                    new_data["user"], new_data["password"], new_data["port"],
                    conn_data["id"]
                ))
                conn.commit()
                conn.close()
                self.load_data()
                self.refresh_all_comboboxes()

                current_tab = self.tab_widget.currentWidget()
                if current_tab:
                    combo_box = current_tab.findChild(
                        QComboBox, "db_combo_box")
                    if combo_box:
                        full_text = ""
                        # build combo text label like: Category -> Subcategory -> Name
                        conn = sqlite.connect("hierarchy36.db")
                        c = conn.cursor()
                        c.execute("""
            SELECT c.name, sc.name
            FROM items i
            JOIN subcategories sc ON i.subcategory_id = sc.id
            JOIN categories c ON sc.category_id = c.id
            WHERE i.id = ?
                       """, (conn_data["id"],))
                        row = c.fetchone()
                        conn.close()

                        if row:
                            cat, subcat = row
                            full_text = f"{cat} -> {subcat} -> {new_data['name']}"
                            index = combo_box.findText(
                                full_text, Qt.MatchFlag.MatchExactly)
                            if index != -1:
                                combo_box.setCurrentIndex(index)

                self.status.showMessage("PostgreSQL connection updated.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to update PostgreSQL connection:\n{e}")

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy36.db')
            c = conn.cursor()
            parent_id = parent_item.data(Qt.ItemDataRole.UserRole+1)
            c.execute(
                "INSERT INTO subcategories (name, category_id) VALUES (?, ?)", (name, parent_id))
            conn.commit()
            conn.close()
            self.load_data()

    def add_postgres_connection(self, parent_item):
        subcat_id = parent_item.data(Qt.ItemDataRole.UserRole + 1)
        dialog = PostgresConnectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                conn = sqlite.connect("hierarchy36.db")
                c = conn.cursor()
                c.execute("""
                    INSERT INTO items (name, subcategory_id, host, "database", "user", password, port)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (data["name"], subcat_id, data["host"], data["database"], data["user"], data["password"], data["port"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.refresh_all_comboboxes()
                self.status.showMessage(
                    "PostgreSQL connection added successfully.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to save PostgreSQL connection:\n{e}")

    def add_sqlite_connection(self, parent_item):
        subcat_id = parent_item.data(Qt.ItemDataRole.UserRole + 1)
        dialog = SQLiteConnectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                conn = sqlite.connect("hierarchy36.db")
                c = conn.cursor()
                c.execute("""
                    INSERT INTO items (name, subcategory_id, db_path) VALUES (?, ?, ?)
                """, (data["name"], subcat_id, data["db_path"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.refresh_all_comboboxes()
                self.status.showMessage(
                    "SQLite connection added successfully.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to save SQLite connection:\n{e}")

    def edit_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)

        if conn_data and conn_data.get("db_path"):
            dialog = SQLiteConnectionDialog(self, conn_data=conn_data)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                new_data = dialog.get_data()
                try:
                    conn = sqlite.connect("hierarchy36.db")
                    c = conn.cursor()
                    c.execute("""
                        UPDATE items SET name = ?, db_path = ? WHERE id = ?
                    """, (new_data["name"], new_data["db_path"], new_data["id"]))
                    conn.commit()
                    conn.close()
                    self.load_data()
                    self.refresh_all_comboboxes()
                    self.status.showMessage("SQLite connection updated.", 3000)
                except Exception as e:
                    QMessageBox.critical(
                        self, "Error", f"Failed to update SQLite connection:\n{e}")

    def delete_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        item_id = conn_data.get("id")

        reply = QMessageBox.question(self, "Delete Connection", "Are you sure you want to delete this connection?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            try:
                conn = sqlite.connect("hierarchy36.db")
                c = conn.cursor()
                c.execute("DELETE FROM items WHERE id = ?", (item_id,))
                conn.commit()
                conn.close()
                self.load_data()
                self.refresh_all_comboboxes()
                self.status.showMessage("Connection deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to delete item:\n{e}")

    def refresh_all_comboboxes(self):
        """Iterate through all tabs and refresh their combo boxes."""
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            combo_box = tab.findChild(QComboBox, "db_combo_box")
            if combo_box:
                current_text = combo_box.currentText()
                self.load_joined_items(combo_box)
                new_index = combo_box.findText(current_text)
                if new_index != -1:
                    combo_box.setCurrentIndex(new_index)

    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy36.db")
            cursor = conn.cursor()
            combo_box.clear()

            cursor.execute("""
            SELECT 
                c.name, sc.name, i.name,
                i.host, i.database, i.user, i.password, i.port
            FROM categories c
            JOIN subcategories sc ON sc.category_id = c.id
            JOIN items i ON i.subcategory_id = sc.id
            """)
            pg_rows = cursor.fetchall()
            for row in pg_rows:
                visible_text = f"{row[0]} -> {row[1]} -> {row[2]}"
                conn_data = {"host": row[3], "database": row[4],
                             "user": row[5], "password": row[6], "port": row[7]}
                combo_box.addItem(visible_text, conn_data)

            cursor.execute("""
                SELECT c.name, sc.name, i.name, i.db_path
                FROM categories c
                JOIN subcategories sc ON sc.category_id = c.id
                JOIN items i ON i.subcategory_id = sc.id
                WHERE i.db_path IS NOT NULL
            """)
            sqlite_rows = cursor.fetchall()
            for row in sqlite_rows:
                visible_text = f"{row[0]} -> {row[1]} -> {row[2]}"
                conn_data = {"db_path": row[3]}
                combo_box.addItem(visible_text, conn_data)

            conn.close()

        except Exception as e:
            self.status.showMessage(f"Error loading connections: {e}", 4000)

    def execute_query(self):
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            return

        # --- <<< MODIFIED: Find widgets in the current tab's new structure >>> ---
        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")
        stacked_widget = current_tab.findChild(
            QStackedWidget, "results_stacked_widget")

        if not stacked_widget:
            return  # Should not happen if tabs are created correctly

        table_view = stacked_widget.widget(0)  # Table view is at index 0
        spinner_label = stacked_widget.findChild(QLabel, "spinner_label")

        query = query_editor.toPlainText().strip()
        if not db_combo_box.currentText() or not query:
            self.status.showMessage("Database or query is empty", 3000)
            return

        # --- <<< MODIFIED: Spinner activation logic >>> ---
        if spinner_label and spinner_label.movie():
            stacked_widget.setCurrentIndex(1)  # Show spinner page
            spinner_label.movie().start()
            QApplication.processEvents()

        conn = None
        try:
            index = db_combo_box.currentIndex()
            conn_data = db_combo_box.itemData(index)

            if not conn_data:
                QMessageBox.warning(self, "Missing Info",
                                    "Incomplete connection information.")
                raise ConnectionError("Incomplete connection information.")

            if "db_path" in conn_data:  # SQLite
                conn = sqlite.connect(conn_data["db_path"])
            else:  # PostgreSQL
                conn = psycopg2.connect(
                    host=conn_data["host"],
                    database=conn_data["database"],
                    user=conn_data["user"],
                    password=conn_data["password"],
                    port=int(conn_data["port"])
                )

            cursor = conn.cursor()
            cursor.execute(query)

            if query.lower().strip().startswith("select"):
                if cursor.description:
                    results = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    model = QStandardItemModel()
                    model.setHorizontalHeaderLabels(columns)
                    for row in results:
                        model.appendRow([QStandardItem(str(cell))
                                        for cell in row])
                    table_view.setModel(model)
                # Query that returns no results (e.g. SELECT on empty table)
                else:
                    # Clear the table
                    table_view.setModel(QStandardItemModel())
            else:
                conn.commit()
                # Clear table after non-SELECT
                table_view.setModel(QStandardItemModel())

            self.status.showMessage("Query executed successfully", 3000)

        except Exception as e:
            self.status.showMessage(f"Error: {e}", 5000)
            QMessageBox.critical(self, "Query Execution Error",
                                 f"An error occurred:\n\n{e}")
        finally:
            if conn:
                conn.close()
            # --- <<< MODIFIED: Spinner deactivation logic >>> ---
            if spinner_label and spinner_label.movie():
                spinner_label.movie().stop()
            if stacked_widget:
                stacked_widget.setCurrentIndex(0)  # Switch back to table view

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
                SELECT schema_name FROM information_schema.schemata
                WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
                ORDER BY schema_name;
            """)
            schemas = cursor.fetchall()

            for (schema_name,) in schemas:
                schema_item = QStandardItem(schema_name)
                schema_item.setEditable(False)
                schema_item.setData(schema_name, Qt.ItemDataRole.UserRole)
                schema_item.appendRow(QStandardItem("Loading..."))
                self.pg_schema_model.appendRow(schema_item)

            self.pg_schema_tree.expanded.connect(self.load_tables_on_expand)
        except Exception as e:
            self.status.showMessage(f"Error loading schemas: {e}", 5000)

    def load_tables_on_expand(self, index: QModelIndex):
        item = self.pg_schema_model.itemFromIndex(index)
        if not item or (item.rowCount() > 0 and item.child(0).text() != "Loading..."):
            return

        item.removeRows(0, item.rowCount())
        schema_name = item.data(Qt.ItemDataRole.UserRole)

        try:
            cursor = self.pg_conn.cursor()
            cursor.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = %s ORDER BY table_name;
            """, (schema_name,))
            tables = cursor.fetchall()

            for (table_name,) in tables:
                table_item = QStandardItem(table_name)
                table_item.setEditable(False)
                item.appendRow(table_item)

        except Exception as e:
            self.status.showMessage(f"Error expanding schema: {e}", 5000)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    if not os.path.exists('hierarchy36.db'):
        conn = sqlite.connect('hierarchy36.db')
        c = conn.cursor()
        c.execute('''
            CREATE TABLE categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')
        c.execute('''
            CREATE TABLE subcategories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category_id INTEGER,
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        ''')
        c.execute('''
            CREATE TABLE items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                subcategory_id INTEGER,
                host TEXT,
                "database" TEXT,
                "user" TEXT,
                password TEXT,
                port INTEGER,
                db_path TEXT,
                FOREIGN KEY (subcategory_id) REFERENCES subcategories (id)
            )
        ''')
        c.execute("INSERT INTO categories (name) VALUES ('PostgreSQL Connections')")
        c.execute("INSERT INTO categories (name) VALUES ('SQLite Connections')")
        conn.commit()
        conn.close()

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
