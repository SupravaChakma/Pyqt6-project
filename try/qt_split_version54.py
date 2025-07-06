import sys
import os
import time
import psycopg2
import sqlite3 as sqlite
from functools import partial
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget, QStatusBar, QToolBar, QFileDialog,
    QSizePolicy, QPushButton, QInputDialog, QMessageBox, QMenu, QAbstractItemView, QDialog, QFormLayout, QHBoxLayout,
    QStackedWidget, QLabel
)
from functools import partial
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFont, QMovie
from PyQt6.QtCore import Qt, QDir, QModelIndex, QSize, QObject, pyqtSignal, QRunnable, QThreadPool, QTimer


# --- NEW: Signals class for QRunnable worker ---
# QRunnable cannot have its own signals as it's not a QObject.
# This helper class will live on the main thread and emit signals on behalf of the worker.
class QuerySignals(QObject):
    finished = pyqtSignal(list, list, int, float, bool)
    error = pyqtSignal(str)


# --- MODIFIED: Worker now inherits from QRunnable for use with QThreadPool ---
class RunnableQuery(QRunnable):
    """
    Runnable worker for executing database queries in the background using QThreadPool.
    """

    def __init__(self, conn_data, query, signals):
        super().__init__()
        self.conn_data = conn_data
        self.query = query
        self.signals = signals  # The object that will emit signals back to the main thread

    def run(self):
        conn = None
        try:
            start_time = time.time()
            if not self.conn_data:
                raise ConnectionError("Incomplete connection information.")

            # Establish connection based on type
            if "db_path" in self.conn_data and self.conn_data["db_path"]:
                conn = sqlite.connect(self.conn_data["db_path"])
            else:
                conn = psycopg2.connect(
                    host=self.conn_data["host"], database=self.conn_data["database"],
                    user=self.conn_data["user"], password=self.conn_data["password"],
                    port=int(self.conn_data["port"])
                )

            cursor = conn.cursor()
            cursor.execute(self.query)

            row_count = 0
            is_select_query = self.query.lower().strip().startswith("select")
            results = []
            columns = []

            if is_select_query:
                if cursor.description:
                    columns = [desc[0] for desc in cursor.description]
                    results = cursor.fetchall()
                    row_count = len(results)
                else:
                    row_count = 0
            else:
                conn.commit()
                row_count = cursor.rowcount if cursor.rowcount != -1 else 0

            elapsed_time = time.time() - start_time
            # Emit the finished signal via the signals object
            self.signals.finished.emit(
                results, columns, row_count, elapsed_time, is_select_query)

        except Exception as e:
            # Emit the error signal via the signals object
            self.signals.error.emit(str(e))
        finally:
            if conn:
                conn.close()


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

        self.setWindowTitle(
            "Edit SQLite Connection" if is_editing else "New SQLite Connection")

        self.name_input = QLineEdit()
        self.path_input = QLineEdit()

        form = QFormLayout()
        form.addRow("Connection Name:", self.name_input)
        form.addRow("Database Path:", self.path_input)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_file)
        self.create_btn = QPushButton("Create New DB")
        self.create_btn.clicked.connect(self.create_new_db)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.browse_btn)
        path_layout.addWidget(self.create_btn)
        form.addRow("", path_layout)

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
        self.setWindowTitle("SQL Client")
        self.setGeometry(100, 100, 1200, 800)

        self.thread_pool = QThreadPool.globalInstance()
        print(
            f"Using a thread pool with max {self.thread_pool.maxThreadCount()} threads.")

        self.tab_timers = {}  # {tab_widget: {"timer": QTimer, "start_time": float}}
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        # --- REMOVED: Main status label is no longer needed for query status ---
        self.status_message_label = QLabel()  # Empty label
        self.status.addWidget(self.status_message_label)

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
        self.model.setHorizontalHeaderLabels(['Object Explorer'])
        self.tree.setModel(self.model)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(self.tree)

        self.pg_schema_tree = QTreeView()
        self.pg_schema_model = QStandardItemModel()
        self.pg_schema_model.setHorizontalHeaderLabels(["Database Schema"])
        self.pg_schema_tree.setModel(self.pg_schema_model)

        self.pg_schema_tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.pg_schema_tree.customContextMenuRequested.connect(
            self.show_pg_schema_context_menu)
        vertical_splitter.addWidget(self.pg_schema_tree)

        vertical_splitter.setSizes([240, 360])
        left_layout.addWidget(vertical_splitter)
        main_splitter.addWidget(left_panel)

        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)
        main_splitter.addWidget(self.tab_widget)

        self.load_data()
        self.add_tab()

        main_splitter.setSizes([280, 920])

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

        results_container = QWidget()
        results_layout = QVBoxLayout(results_container)
        results_layout.setContentsMargins(0, 5, 0, 0)

        stacked_widget = QStackedWidget()
        stacked_widget.setObjectName("results_stacked_widget")

        table_view = QTableView()
        table_view.setObjectName("result_table")
        stacked_widget.addWidget(table_view)

        spinner_overlay_widget = QWidget()
        spinner_layout = QHBoxLayout(spinner_overlay_widget)
        spinner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spinner_movie = QMovie("assets/spinner.gif")
        spinner_label = QLabel()
        if not spinner_movie.isValid():
            print("Error: Could not load spinner.gif.")
            spinner_label.setText("Loading...")
        else:
            spinner_label.setMovie(spinner_movie)

        spinner_movie.setScaledSize(QSize(32, 32))
        spinner_label.setObjectName("spinner_label")

        loading_text_label = QLabel("Waiting for query to complete...")
        font = QFont()
        font.setPointSize(10)
        loading_text_label.setFont(font)
        loading_text_label.setStyleSheet("color: #555;")

        spinner_layout.addWidget(spinner_label)
        spinner_layout.addWidget(loading_text_label)
        stacked_widget.addWidget(spinner_overlay_widget)
        stacked_widget.setCurrentIndex(0)

        results_layout.addWidget(stacked_widget)

        # --- CHANGED: Initial text is now empty as per new request ---
        tab_status_label = QLabel("")
        tab_status_label.setObjectName("tab_status_label")
        tab_status_label.setContentsMargins(5, 0, 5, 0)
        results_layout.addWidget(tab_status_label)

        vertical_splitter.addWidget(results_container)

        vertical_splitter.setSizes([300, 300])
        layout.addWidget(vertical_splitter)

        tab_content.setLayout(layout)
        index = self.tab_widget.addTab(
            tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        self.tab_widget.setCurrentIndex(index)
        self.renumber_tabs()

    def close_tab(self, index):

        tab = self.tab_widget.widget(index)
        if tab in self.tab_timers:
            self.tab_timers[tab]["timer"].stop()
            del self.tab_timers[tab]

        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
            self.renumber_tabs()
        else:
            self.status.showMessage("Must keep at least one tab", 3000)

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
                # Using temporary message for schema loading as it's not query related
                self.status.showMessage(
                    f"Loading schema for {conn_data.get('name')}...", 3000)
                self.load_postgres_schema(conn_data)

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

        if depth == 1:
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)
        elif depth == 2:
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
        elif depth == 3:
            conn_data = item.data(Qt.ItemDataRole.UserRole)
            if conn_data:
                if conn_data.get("db_path"):
                    edit_action = QAction("Edit Connection", self)
                    edit_action.triggered.connect(lambda: self.edit_item(item))
                    menu.addAction(edit_action)
                elif conn_data.get("host"):
                    edit_action = QAction("Edit Connection", self)
                    edit_action.triggered.connect(
                        lambda: self.edit_pg_item(item))
                    menu.addAction(edit_action)
                delete_action = QAction("Delete Connection", self)
                delete_action.triggered.connect(lambda: self.delete_item(item))
                menu.addAction(delete_action)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def edit_pg_item(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        if not conn_data:
            return

        dialog = PostgresConnectionDialog(self, is_editing=True)
        dialog.name_input.setText(conn_data.get("name", ""))
        dialog.host_input.setText(conn_data.get("host", ""))
        dialog.port_input.setText(str(conn_data.get("port", "")))
        dialog.db_input.setText(conn_data.get("database", ""))
        dialog.user_input.setText(conn_data.get("user", ""))
        dialog.password_input.setText(conn_data.get("password", ""))

        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_data = dialog.get_data()
            try:
                conn = sqlite.connect("hierarchy.db")
                c = conn.cursor()
                c.execute("""
                UPDATE items SET name = ?, host = ?, database = ?, user = ?, password = ?, port = ? WHERE id = ?
                """, (new_data["name"], new_data["host"], new_data["database"], new_data["user"], new_data["password"], new_data["port"], conn_data["id"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.refresh_all_comboboxes()
                self.status.showMessage("PostgreSQL connection updated.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to update PostgreSQL connection:\n{e}")

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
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
                conn = sqlite.connect("hierarchy.db")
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
                conn = sqlite.connect("hierarchy.db")
                c = conn.cursor()
                c.execute("INSERT INTO items (name, subcategory_id, db_path) VALUES (?, ?, ?)",
                          (data["name"], subcat_id, data["db_path"]))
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
                    conn = sqlite.connect("hierarchy.db")
                    c = conn.cursor()
                    c.execute("UPDATE items SET name = ?, db_path = ? WHERE id = ?",
                              (new_data["name"], new_data["db_path"], new_data["id"]))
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
                conn = sqlite.connect("hierarchy.db")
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
            conn = sqlite.connect("hierarchy.db")
            cursor = conn.cursor()
            combo_box.clear()

            cursor.execute("""
            SELECT 
                c.name, sc.name, i.name,
                i.host, i.database, i.user, i.password, i.port,
                i.db_path, i.id, i.usage_count
            FROM categories c
            JOIN subcategories sc ON sc.category_id = c.id
            JOIN items i ON i.subcategory_id = sc.id
            ORDER BY i.usage_count DESC, c.name, sc.name, i.name
            """)

            all_items = cursor.fetchall()
            conn.close()

            for row in all_items:
                cat_name, subcat_name, item_name, host, db, user, pwd, port, db_path, item_id, usage_count = row
                visible_text = f"{cat_name} -> {subcat_name} -> {item_name}"
                conn_data = {
                    "id": item_id, "host": host, "database": db, "user": user,
                    "password": pwd, "port": port, "db_path": db_path
                }
                combo_box.addItem(visible_text, conn_data)
        except Exception as e:
            self.status.showMessage(f"Error loading connections: {e}", 4000)

    def execute_query(self):
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")
        tab_status_label = current_tab.findChild(QLabel, "tab_status_label")
        query = query_editor.toPlainText().strip()

        if not db_combo_box.currentText() or not query:
            self.status.showMessage("Database or query is empty", 3000)
            return

        # Timer
        timer = QTimer()
        start_time = time.time()
        # for every tab
        self.tab_timers[current_tab] = {
            "timer": timer,
            "start_time": start_time
        }
        # update timer lambda
        timer.timeout.connect(
            partial(self.update_timer_label, tab_status_label, current_tab))
        timer.start(100)

        # Start spinner
        stacked_widget = current_tab.findChild(
            QStackedWidget, "results_stacked_widget")
        spinner_label = stacked_widget.findChild(QLabel, "spinner_label")
        stacked_widget.setCurrentIndex(1)
        if spinner_label and spinner_label.movie():
            spinner_label.movie().start()

        # Update usage count
        index = db_combo_box.currentIndex()
        conn_data = db_combo_box.itemData(index)
        item_id = conn_data.get("id")
        if item_id:
            try:
                conn = sqlite.connect("hierarchy.db")
                c = conn.cursor()
                c.execute(
                    "UPDATE items SET usage_count = usage_count + 1 WHERE id = ?", (item_id,))
                conn.commit()
                conn.close()
            except Exception as e:
                print(f"Could not update usage count: {e}")

        signals = QuerySignals()
        runnable = RunnableQuery(conn_data, query, signals)

        signals.finished.connect(
            partial(self.handle_query_result, current_tab))
        signals.error.connect(partial(self.handle_query_error, current_tab))

        # --- CHANGED: Update the per-tab status label with the new format ---
        if tab_status_label:
            tab_status_label.setText(
                "Total Rows 0 of 0, Waiting for  query to complete...")

        # --- REMOVED: No more messages in the main status bar for query execution ---
        # self.status_message_label.setText("Executing query...")

        self.thread_pool.start(runnable)

    def update_timer_label(self, label, tab):
        if not label or tab not in self.tab_timers:
            return
        elapsed = time.time() - self.tab_timers[tab]["start_time"]
        label.setText(
            f"Waiting for query to complete... Running: {elapsed:.1f} sec")

    def handle_query_result(self, target_tab, results, columns, row_count, elapsed_time, is_select_query):
        # if not target_tab:
        #     return

        if target_tab in self.tab_timers:
            self.tab_timers[target_tab]["timer"].stop()
            elapsed = time.time() - self.tab_timers[target_tab]["start_time"]
            del self.tab_timers[target_tab]
        else:
            elapsed = 0

        table_view = target_tab.findChild(QTableView, "result_table")
        tab_status_label = target_tab.findChild(QLabel, "tab_status_label")

        if is_select_query:
            model = QStandardItemModel()
            for col in columns:
                header_item = QStandardItem(col)
                font = header_item.font()
                font.setBold(True)
                header_item.setFont(font)
                model.setHorizontalHeaderItem(
                    columns.index(col), header_item)
            for row in results:
                model.appendRow([QStandardItem(str(cell)) for cell in row])
            table_view.setModel(model)
            message = f"Query executed successfully | Total rows: {row_count} | Time: {elapsed_time:.2f} sec"
        else:
            table_view.setModel(QStandardItemModel())
            message = f"Command executed successfully | Rows affected: {row_count} | Time: {elapsed_time:.2f} sec"

        if tab_status_label:
            tab_status_label.setText(message)

        # --- REMOVED: Do not reset the main status bar label ---
        # self.status_message_label.setText("Ready")
        self.stop_spinner(target_tab)
        self.refresh_all_comboboxes()

    def handle_query_error(self, target_tab, error_message):
        # if not target_tab:
        #     return
        if target_tab in self.tab_timers:
            self.tab_timers[target_tab]["timer"].stop()
            del self.tab_timers[target_tab]

        tab_status_label = target_tab.findChild(QLabel, "tab_status_label")
        if tab_status_label:
            tab_status_label.setText(f"Error: {error_message}")

        # --- REMOVED: Do not set error message in the main status bar ---
        # self.status_message_label.setText("Error occurred")
        QMessageBox.critical(self, "Query Execution Error",
                             f"An error occurred:\n\n{error_message}")
        self.stop_spinner(target_tab)

    def stop_spinner(self, target_tab):
        if not target_tab:
            return

        stacked_widget = target_tab.findChild(
            QStackedWidget, "results_stacked_widget")
        spinner_label = stacked_widget.findChild(QLabel, "spinner_label")

        if spinner_label and spinner_label.movie():
            spinner_label.movie().stop()

        stacked_widget.setCurrentIndex(0)

    def load_postgres_schema(self, conn_data):
        try:
            self.pg_schema_model.clear()
            self.pg_schema_model.setHorizontalHeaderLabels(["Schemas"])

            self.pg_conn = psycopg2.connect(
                host=conn_data["host"], database=conn_data["database"],
                user=conn_data["user"], password=conn_data["password"],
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

    def show_pg_schema_context_menu(self, position):
        index = self.pg_schema_tree.indexAt(position)
        if not index.isValid():
            return

        item = self.pg_schema_model.itemFromIndex(index)
        parent = item.parent()

        if not parent:
            return  # স্কিমা নামের উপর ক্লিক হলে কিছু না হবে

        schema_name = parent.data(Qt.ItemDataRole.UserRole)
        table_name = item.text()

        # Debug check
        print(f"Context Menu - Schema: {schema_name}, Table: {table_name}")
        menu = QMenu()
        query_action = QAction("Query all rows from Table", self)
        query_action.triggered.connect(
            lambda: self.query_all_rows(schema_name, table_name))
        menu.addAction(query_action)

        menu.exec(self.pg_schema_tree.viewport().mapToGlobal(position))

    def query_all_rows(self, schema_name, table_name):
        full_query = f'SELECT * FROM "{schema_name}"."{table_name}"'

        # Right-side current tab থেকে দরকারি widget গুলো বের করা
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        tab_status_label = current_tab.findChild(QLabel, "tab_status_label")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")

        if query_editor:
            query_editor.setPlainText(full_query)

        if db_combo_box:
            # PostgreSQL connection selected কিনা চেক করুন
            current_data = db_combo_box.currentData()
            # host থাকলে PostgreSQL
            if current_data and current_data.get("host"):
                self.execute_query()
            else:
                QMessageBox.warning(self, "Invalid Connection",
                                    "Please select a PostgreSQL connection first.")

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

    db_file = 'hierarchy.db'
    db_exists = os.path.exists(db_file)
    conn = sqlite.connect(db_file)
    c = conn.cursor()

    if not db_exists:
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
                host TEXT, "database" TEXT, "user" TEXT, password TEXT, port INTEGER, db_path TEXT,
                FOREIGN KEY (subcategory_id) REFERENCES subcategories (id)
            )
        ''')
        c.execute("INSERT INTO categories (name) VALUES ('PostgreSQL Connections')")
        c.execute("INSERT INTO categories (name) VALUES ('SQLite Connections')")
        conn.commit()

    c.execute("PRAGMA table_info(items)")
    columns = [info[1] for info in c.fetchall()]
    if 'usage_count' not in columns:
        c.execute(
            "ALTER TABLE items ADD COLUMN usage_count INTEGER NOT NULL DEFAULT 0")
        conn.commit()

    conn.close()

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
