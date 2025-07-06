import sys
import re
import psycopg2
import sqlite3 as sqlite
import os
import oracledb
import time # Import the time module

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget,
    QStatusBar, QToolBar, QSizePolicy, QPushButton, QInputDialog, QMessageBox,
    QMenu, QAbstractItemView, QDialog, QFormLayout, QDialogButtonBox, QStackedWidget,
    QFileDialog, QHBoxLayout, QLabel
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QMovie
from PyQt6.QtCore import Qt, QDir, QModelIndex, QThread, pyqtSignal, QObject,QSize


# --- Worker Thread for Database Operations ---
class QueryWorker(QObject):
    finished = pyqtSignal(object)  # Emits results or None on success
    error = pyqtSignal(str)        # Emits error message on failure
    rows_affected = pyqtSignal(int) # Emits number of rows affected for DML

    def __init__(self, conn_data, query):
        super().__init__()
        self.conn_data = conn_data
        self.query = query

    def run(self):
        conn_obj = None
        try:
            conn_type = self.conn_data["connection_type"]
            if conn_type == "SQLite":
                conn_obj = sqlite.connect(self.conn_data["db_path"])
            elif conn_type == "PostgreSQL":
                conn_obj = psycopg2.connect(host=self.conn_data["host"], database=self.conn_data["database"], user=self.conn_data["user"], password=self.conn_data.get("password", ""), port=int(self.conn_data["port"]))
            elif conn_type == "Oracle" and oracledb:
                dsn = f"{self.conn_data['host']}:{self.conn_data['port']}/{self.conn_data['database']}"
                conn_obj = oracledb.connect(user=self.conn_data["user"], password=self.conn_data.get("password", ""), dsn=dsn)
            else:
                self.error.emit(f"Connection type '{conn_type}' is not supported.")
                return

            cursor = conn_obj.cursor()
            cursor.execute(self.query)

            if self.query.lower().strip().startswith("select"):
                results = cursor.fetchall()
                description = cursor.description
                self.finished.emit({"results": results, "description": description})
            else:
                conn_obj.commit()
                self.rows_affected.emit(cursor.rowcount)
                self.finished.emit(None) # No results for DML
        except Exception as e:
            self.error.emit(str(e))
        finally:
            if conn_obj:
                conn_obj.close()

# --- Base Connection Dialog for common functionality ---
class BaseConnectionDialog(QDialog):
    def __init__(self, main_window_instance, connection_type,
                 initial_parent_subcat_id=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window_instance
        self.connection_type = connection_type
        self.current_connection_id = None
        self.initial_parent_subcat_id = initial_parent_subcat_id
        self.setWindowTitle(f"{self.connection_type} Connection")
        self.setMinimumWidth(420)
        self.form_layout = QFormLayout()
        self.main_layout = QVBoxLayout(self)
        self.existing_connections_layout = QHBoxLayout()
        self.existing_connections_combo = QComboBox(self)
        self.existing_connections_combo.setPlaceholderText("Select existing connection")
        self.existing_connections_combo.currentIndexChanged.connect(self._load_selected_connection_for_editing)
        self.load_button = QPushButton("Load", self)
        self.load_button.clicked.connect(self._load_selected_connection_for_editing_explicit)
        self.delete_button = QPushButton("Delete", self)
        self.delete_button.clicked.connect(self._delete_selected_connection)
        for w in (self.existing_connections_combo, self.load_button, self.delete_button):
            self.existing_connections_layout.addWidget(w)
        self.main_layout.addLayout(self.existing_connections_layout)
        self.name_input = QLineEdit(self)
        self.form_layout.addRow("Connection Name:", self.name_input)
        self.buttons = QDialogButtonBox(Qt.Orientation.Horizontal, self)
        self.cancel_button = self.buttons.addButton(QDialogButtonBox.StandardButton.Cancel)
        self.cancel_button.clicked.connect(self.reject)
        self.create_button = self.buttons.addButton("Create", QDialogButtonBox.ButtonRole.AcceptRole)
        self.save_button = self.buttons.addButton("Save", QDialogButtonBox.ButtonRole.AcceptRole)
        self.test_button = self.buttons.addButton("Test Connection", QDialogButtonBox.ButtonRole.ActionRole)
        self.create_button.clicked.connect(self.accept)
        self.save_button.clicked.connect(self.accept)
        self.test_button.clicked.connect(self.test_connection)
        self.main_layout.addLayout(self.form_layout)
        self.main_layout.addWidget(self.buttons)
        self.name_input.textChanged.connect(self._on_name_input_changed)
        self.load_existing_connections()
        self._update_button_states()

    def load_existing_connections(self):
        self.existing_connections_combo.blockSignals(True)
        self.existing_connections_combo.clear()
        self.existing_connections_combo.addItem("")
        conn = sqlite.connect("hierarchy.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM items WHERE connection_type=? ORDER BY name;", (self.connection_type,))
        for cid, cname in cursor.fetchall():
            self.existing_connections_combo.addItem(cname, cid)
        cursor.close()
        conn.close()
        self.existing_connections_combo.blockSignals(False)

    def _update_button_states(self):
        self.create_button.setEnabled(self.current_connection_id is None)
        self.save_button.setEnabled(self.current_connection_id is not None)
        has_selection = self.existing_connections_combo.currentIndex() > 0
        self.load_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    def _on_name_input_changed(self):
        if not self.name_input.text():
            self.current_connection_id = None
        self._update_button_states()

    def _load_selected_connection_for_editing_explicit(self):
        self._load_selected_connection_for_editing(self.existing_connections_combo.currentIndex())

    def _load_selected_connection_for_editing(self, index):
        if index <= 0:
            self.current_connection_id = None
            self.clear_fields()
            self._update_button_states()
            return
        conn_id = self.existing_connections_combo.itemData(index)
        if conn_id is None: return
        conn = sqlite.connect("hierarchy.db")
        c = conn.cursor()
        c.execute("SELECT name, host, database, user, password, port, db_path FROM items WHERE id=?", (conn_id,))
        row = c.fetchone()
        c.close()
        conn.close()
        if not row: return
        self.current_connection_id = conn_id
        data = {"name": row[0], "host": row[1], "database": row[2], "user": row[3], "password": row[4], "port": row[5], "db_path": row[6]}
        self._populate_fields(data)
        self._update_button_states()

    def _delete_selected_connection(self):
        if self.current_connection_id is None:
            QMessageBox.warning(self, "Delete Connection", "No connection selected to delete.")
            return
        if QMessageBox.question(self, "Delete Connection", "Delete selected connection permanently?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        conn = sqlite.connect("hierarchy.db")
        c = conn.cursor()
        c.execute("DELETE FROM items WHERE id=?", (self.current_connection_id,))
        conn.commit()
        conn.close()
        self.main_window.load_data()
        self.load_existing_connections()
        self.clear_fields()
        self.current_connection_id = None
        self._update_button_states()

    def clear_fields(self): self.name_input.clear()
    def _populate_fields(self, data: dict): pass
    def get_connection_details(self): return {}
    def test_connection(self): QMessageBox.information(self, "Test", "Test connection not implemented.")

    def accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Connection name is required.")
            return
        details = self.get_connection_details()
        if details is None: return
        if self.current_connection_id is None:
            self.main_window._insert_connection_details(details, self.initial_parent_subcat_id)
        else:
            self.main_window._update_connection_details(self.current_connection_id, details)
        super().accept()

class PostgreSQLConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "PostgreSQL", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage PostgreSQL Connections")
        self.host_input = QLineEdit(self)
        self.database_input = QLineEdit(self)
        self.user_input = QLineEdit(self)
        self.password_input = QLineEdit(self)
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.port_input = QLineEdit(self)
        self.port_input.setText("5432")
        self.form_layout.insertRow(2, "Host:", self.host_input)
        self.form_layout.insertRow(3, "Database:", self.database_input)
        self.form_layout.insertRow(4, "User:", self.user_input)
        self.form_layout.insertRow(5, "Password:", self.password_input)
        self.form_layout.insertRow(6, "Port:", self.port_input)

    def clear_fields(self):
        super().clear_fields()
        self.host_input.clear(); self.database_input.clear(); self.user_input.clear(); self.password_input.clear()
        self.port_input.setText("5432")

    def _populate_fields(self, data):
        self.name_input.setText(data.get("name", "")); self.host_input.setText(data.get("host", ""))
        self.database_input.setText(data.get("database", "")); self.user_input.setText(data.get("user", ""))
        self.password_input.setText(data.get("password", "")); self.port_input.setText(str(data.get("port", 5432)))

    def test_connection(self):
        host, database, user, password, port = self.host_input.text(), self.database_input.text(), self.user_input.text(), self.password_input.text(), self.port_input.text()
        if not all([host, database, user, port]):
            QMessageBox.warning(self, "Missing Information", "Please fill all PostgreSQL connection details for testing.")
            return
        try:
            psycopg2.connect(host=host, database=database, user=user, password=password, port=int(port)).close()
            QMessageBox.information(self, "Connection Test", "PostgreSQL connection successful!")
        except ValueError: QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
        except psycopg2.OperationalError as op_err: QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to PostgreSQL:\n\n{op_err}")
        except Exception as e: QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")

    def get_connection_details(self):
        try: port = int(self.port_input.text())
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
            return None
        return {"name": self.name_input.text(), "connection_type": "PostgreSQL", "host": self.host_input.text(), "database": self.database_input.text(), "user": self.user_input.text(), "password": self.password_input.text(), "port": port, "db_path": None}

class SQLiteConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "SQLite", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage SQLite Connections")
        self.sqlite_path_hbox = QHBoxLayout()
        self.db_path_input = QLineEdit(self)
        self.sqlite_path_hbox.addWidget(self.db_path_input)
        self.browse_button = QPushButton("Browse...", self)
        self.browse_button.clicked.connect(self.browse_sqlite_path)
        self.sqlite_path_hbox.addWidget(self.browse_button)
        self.form_layout.insertRow(2, "Database Path:", self.sqlite_path_hbox)

    def clear_fields(self): super().clear_fields(); self.db_path_input.clear()
    def _populate_fields(self, data): self.name_input.setText(data.get("name", "")); self.db_path_input.setText(data.get("db_path", ""))
    def browse_sqlite_path(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select SQLite Database", QDir.homePath(), "SQLite Database Files (*.db *.sqlite *.sqlite3);;All Files (*)")
        if file_path: self.db_path_input.setText(file_path)

    def test_connection(self):
        db_path = self.db_path_input.text()
        if not db_path:
            QMessageBox.warning(self, "Missing Information", "Please provide a SQLite database path for testing.")
            return
        try:
            sqlite.connect(db_path).close()
            QMessageBox.information(self, "Connection Test", "SQLite connection path is valid.")
        except Exception as e: QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to SQLite:\n\n{e}")

    def get_connection_details(self):
        return {"name": self.name_input.text(), "connection_type": "SQLite", "db_path": self.db_path_input.text(), "host": None, "database": None, "user": None, "password": None, "port": None}

class OracleConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "Oracle", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage Oracle Connections")
        self.user_input = QLineEdit(self); self.password_input = QLineEdit(self); self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.host_input = QLineEdit(self); self.port_input = QLineEdit(self); self.port_input.setText("1521"); self.service_name_input = QLineEdit(self)
        self.form_layout.insertRow(2, "User:", self.user_input); self.form_layout.insertRow(3, "Password:", self.password_input)
        self.form_layout.insertRow(4, "Host:", self.host_input); self.form_layout.insertRow(5, "Port:", self.port_input)
        self.form_layout.insertRow(6, "Service Name/SID:", self.service_name_input)

    def clear_fields(self):
        super().clear_fields(); self.user_input.clear(); self.password_input.clear(); self.host_input.clear()
        self.port_input.setText("1521"); self.service_name_input.clear()

    def _populate_fields(self, data):
        self.name_input.setText(data.get("name", "")); self.user_input.setText(data.get("user", ""))
        self.password_input.setText(data.get("password", "")); self.host_input.setText(data.get("host", ""))
        self.port_input.setText(str(data.get("port", 1521))); self.service_name_input.setText(data.get("database", ""))

    def test_connection(self):
        if oracledb is None:
            QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed.")
            return
        user, password, host, port, service_name = self.user_input.text(), self.password_input.text(), self.host_input.text(), self.port_input.text(), self.service_name_input.text()
        if not all([user, host, port, service_name]):
            QMessageBox.warning(self, "Missing Information", "Please fill all Oracle connection details for testing.")
            return
        try:
            dsn = f"{host}:{int(port)}/{service_name}"
            oracledb.connect(user=user, password=password, dsn=dsn).close()
            QMessageBox.information(self, "Connection Test", "Oracle connection successful!")
        except ValueError: QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
        except oracledb.Error as e: QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to Oracle:\n\n{e}")
        except Exception as e: QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")

    def get_connection_details(self):
        try: port = int(self.port_input.text())
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
            return None
        return {"name": self.name_input.text(), "connection_type": "Oracle", "host": self.host_input.text(), "database": self.service_name_input.text(), "user": self.user_input.text(), "password": self.password_input.text(), "port": port, "db_path": None}

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SQL Database Explorer")
        self.setGeometry(100, 100, 1000, 750)

        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        self.setStatusBar(QStatusBar())
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.tree_connections = QTreeView()
        self.tree_connections.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree_connections.customContextMenuRequested.connect(self.show_context_menu)
        self.tree_connections.clicked.connect(self.item_clicked)
        self.tree_connections.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.model_connections = QStandardItemModel()
        self.model_connections.setHorizontalHeaderLabels(['Object Explorer'])
        self.tree_connections.setModel(self.model_connections)
        self.load_data()
        self.tree_schema = QTreeView()
        self.model_schema = QStandardItemModel()
        self.model_schema.setHorizontalHeaderLabels(['Name', 'Type'])
        self.tree_schema.setModel(self.model_schema)
        self.tree_schema.doubleClicked.connect(self.insert_schema_item_into_query_editor)
        vertical_splitter_left = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter_left.addWidget(self.tree_connections)
        vertical_splitter_left.addWidget(self.tree_schema)
        left_layout.addWidget(vertical_splitter_left)
        vertical_splitter_left.setSizes([300, 300])
        main_splitter.addWidget(left_panel)
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.worksheet_counter = 1
        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)
        main_splitter.addWidget(self.tab_widget)
        self.add_tab()
        main_splitter.setSizes([250, 750])

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"), "Exit", self)
        self.exit_action.triggered.connect(self.close)
        self.execute_action = QAction(QIcon("assets/execute_icon.png"), "Execute", self)
        self.execute_action.triggered.connect(self.execute_query)
        self.add_category_action = QAction("Add New Category", self)
        self.add_category_action.triggered.connect(self.add_category)
        self.new_pg_connection_action = QAction("New PostgreSQL Connection", self)
        self.new_pg_connection_action.triggered.connect(self.show_new_postgresql_connection_dialog)
        self.new_sqlite_connection_action = QAction("New SQLite Connection", self)
        self.new_sqlite_connection_action.triggered.connect(self.show_new_sqlite_connection_dialog)
        self.new_oracle_connection_action = QAction("New Oracle Connection", self)
        self.new_oracle_connection_action.triggered.connect(self.show_new_oracle_connection_dialog)

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        file_menu.addSeparator()
        file_menu.addAction(self.add_category_action)
        file_menu.addAction(self.new_pg_connection_action)
        file_menu.addAction(self.new_sqlite_connection_action)
        if oracledb: file_menu.addAction(self.new_oracle_connection_action)
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        left_spacer, right_spacer = QWidget(), QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(left_spacer)
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        toolbar.addWidget(right_spacer)
        self.addToolBar(toolbar)

    def add_tab(self):
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        # --- NEW: Initialize tab-specific result variables ---
        tab_content._result_data = None
        tab_content._rows_affected_count = None
        tab_content._error_message = None
        tab_content._query_start_time = 0

        db_combo_box = QComboBox()
        db_combo_box.setObjectName("db_combo_box")
        layout.addWidget(db_combo_box)
        self.load_joined_items(db_combo_box)

        # --- নতুন কোড শুরু ---
        # ডিফল্ট কানেকশন সেট করার জন্য
        default_connection_text = "PostgreSQL 16 -> aiven.io -> test_database "
        default_index = db_combo_box.findText(default_connection_text, Qt.MatchFlag.MatchFixedString)
        if default_index != -1:
            db_combo_box.setCurrentIndex(default_index)
        # --- নতুন কোড শেষ ---

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        vertical_splitter.addWidget(text_edit)

        table_view = QTableView()
        table_view.setObjectName("result_table")
        spinner_overlay_widget = QWidget()
        spinner_layout = QHBoxLayout(spinner_overlay_widget)
        spinner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spinner_gif_label = QLabel()
        spinner_movie = QMovie("assets/Spinner.gif")
        spinner_movie.setScaledSize(QSize(40, 40))
        spinner_gif_label.setMovie(spinner_movie)
        spinner_text_label = QLabel("Executing query...")
        spinner_text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spinner_text_label.setStyleSheet("font-size: 16px; color: #333333;")
        spinner_layout.addWidget(spinner_gif_label)
        spinner_layout.addWidget(spinner_text_label)
        results_stack = QStackedWidget()
        results_stack.setObjectName("results_stack")
        results_stack.addWidget(table_view)
        results_stack.addWidget(spinner_overlay_widget)
        vertical_splitter.addWidget(results_stack)
        vertical_splitter.setSizes([300, 300])
        layout.addWidget(vertical_splitter)

        status_label = QLabel("Ready")
        status_label.setObjectName("status_label")
        layout.addWidget(status_label)

        tab_content.setLayout(layout)
        index = self.tab_widget.addTab(tab_content, f"Worksheet {self.worksheet_counter}")
        self.tab_widget.setCurrentIndex(index)
        self.worksheet_counter += 1

    def close_tab(self, index):
        if self.tab_widget.count() > 1:
            tab_to_close = self.tab_widget.widget(index)
            results_stack = tab_to_close.findChild(QStackedWidget, "results_stack")
            if results_stack:
                spinner_widget = results_stack.widget(1)
                spinner_label = spinner_widget.findChild(QLabel)
                if spinner_label and spinner_label.movie():
                    spinner_label.movie().stop()
            self.tab_widget.removeTab(index)
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)

    def show_spinner(self, tab_content, show=True): # Modified to accept tab_content
        if not tab_content: return
        results_stack = tab_content.findChild(QStackedWidget, "results_stack")
        if not results_stack: return
        spinner_widget = results_stack.widget(1)
        spinner_gif_label = spinner_widget.findChildren(QLabel)[0]
        spinner_text_label = spinner_widget.findChildren(QLabel)[1]
        movie = spinner_gif_label.movie()
        if show:
            results_stack.setCurrentIndex(1)
            movie.start()
            spinner_text_label.setText("Waiting for query to execute")
        else:
            movie.stop()
            results_stack.setCurrentIndex(0)

    def execute_query(self):
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            self.statusBar().showMessage("No active tab to execute query.", 3000)
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")
        status_label = current_tab.findChild(QLabel, "status_label")
        query = query_editor.toPlainText().strip()

        if not db_combo_box.currentText() or not query:
            self.statusBar().showMessage("Please select a database connection and enter a query.", 3000)
            return

        if re.search(r'(?i)\bselect\s*\*$', query):
            QMessageBox.critical(self, "Invalid Query", "Invalid query: 'SELECT *' must have a space between SELECT and *.")
            return

        index = db_combo_box.currentIndex()
        conn_data = db_combo_box.itemData(index, Qt.ItemDataRole.UserRole)

        if not conn_data or "connection_type" not in conn_data:
            QMessageBox.warning(self, "Missing Info", "No valid connection information found for the selected item.")
            return

        self.show_spinner(current_tab, True) # Pass current_tab to show_spinner

        # --- MODIFIED: Reset tab-specific state variables and set initial status ---
        current_tab._result_data = None
        current_tab._rows_affected_count = None
        current_tab._error_message = None
        if status_label:
            status_label.setText("Executing query...")
        current_tab._query_start_time = time.time() # Store on current_tab

        self.thread = QThread()
        self.worker = QueryWorker(conn_data, query)
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        # --- MODIFIED: Pass current_tab to slots using lambda ---
        self.worker.finished.connect(lambda result_data: self.on_query_finished(result_data, current_tab))
        self.worker.error.connect(lambda error_message: self.on_query_error(error_message, current_tab))
        self.worker.rows_affected.connect(lambda count: self.on_rows_affected(count, current_tab))
        
        self.worker.finished.connect(self.thread.quit)
        self.worker.error.connect(self.thread.quit)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.deleteLater() # Ensure worker is deleted after thread finishes
        self.thread.finished.connect(lambda: self.on_thread_finished(current_tab)) # Pass current_tab to on_thread_finished

        self.thread.start()

    def on_query_finished(self, result_data, tab_content): # Modified to accept tab_content
        self.show_spinner(tab_content, False) # Pass tab_content to show_spinner
        if not tab_content: return

        table_view = tab_content.findChild(QTableView, "result_table")

        if result_data is not None: # SELECT query
            results = result_data["results"]
            description = result_data["description"]
            # --- MODIFIED: Store result count on tab_content ---
            tab_content._result_data = result_data # Store the full result data
            tab_content._rows_affected_count = len(results) # For consistent naming, though this is select count
            
            model = QStandardItemModel()
            if description:
                model.setHorizontalHeaderLabels([desc[0] for desc in description])
            for row in results:
                model.appendRow([QStandardItem(str(cell)) for cell in row])
            table_view.setModel(model)
        else: # DML query
            tab_content._result_data = None # Clear previous select results
            table_view.setModel(QStandardItemModel())

    def on_rows_affected(self, count, tab_content): # Modified to accept tab_content
        # --- MODIFIED: Store affected rows count on tab_content ---
        tab_content._rows_affected_count = count

    def on_query_error(self, error_message, tab_content): # Modified to accept tab_content
        self.show_spinner(tab_content, False) # Pass tab_content to show_spinner
        # --- MODIFIED: Store error message on tab_content ---
        tab_content._error_message = error_message
        QMessageBox.critical(self, "Query Execution Error", f"An error occurred:\n\n{error_message}")

    def on_thread_finished(self, tab_content): # Modified to accept tab_content
        # --- REWRITTEN: Consolidate all status updates here using tab_content ---
        if not tab_content: return
        status_label = tab_content.findChild(QLabel, "status_label")
        
        # Ensure _query_start_time exists before using it
        if not hasattr(tab_content, '_query_start_time') or tab_content._query_start_time == 0:
            elapsed_time = 0.0 # Or handle as an error case
        else:
            elapsed_time = time.time() - tab_content._query_start_time
        
        final_message = ""

        if tab_content._error_message:
            final_message = f"Error: {tab_content._error_message}"
        elif tab_content._result_data is not None: # Check if select results are present
            count = len(tab_content._result_data["results"])
            final_message = f"Query executed successfully. Total rows: {count}."
        elif tab_content._rows_affected_count is not None:
            count = tab_content._rows_affected_count
            final_message = f"Query executed successfully. {count} rows affected."
        else:
            final_message = "Query executed successfully."

        final_message_with_time = f"{final_message}   (took {elapsed_time:.2f} seconds)"
        if status_label: # Check if status_label exists before setting text
            status_label.setText(final_message_with_time)
        
        # --- NEW: Reset tab-specific variables to avoid stale data ---
        tab_content._result_data = None
        tab_content._rows_affected_count = None
        tab_content._error_message = None
        tab_content._query_start_time = 0

    def load_data(self):
        self.model_connections.clear()
        self.model_connections.setHorizontalHeaderLabels(["Object Explorer"])
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        c.execute("SELECT * FROM categories")
        for cat in c.fetchall():
            cat_item = QStandardItem(cat[1])
            cat_item.setData(cat[0], Qt.ItemDataRole.UserRole)
            cat_item.setData("category", Qt.ItemDataRole.UserRole + 1)
            c.execute("SELECT * FROM subcategories WHERE category_id=?", (cat[0],))
            for subcat in c.fetchall():
                subcat_item = QStandardItem(subcat[1])
                subcat_item.setData(subcat[0], Qt.ItemDataRole.UserRole)
                subcat_item.setData("subcategory", Qt.ItemDataRole.UserRole + 1)
                c.execute("SELECT id, name, connection_type, host, database, user, password, port, db_path FROM items WHERE subcategory_id=?", (subcat[0],))
                for item_row in c.fetchall():
                    item_item = QStandardItem(item_row[1])
                    conn_data = {"id": item_row[0], "name": item_row[1], "connection_type": item_row[2], "host": item_row[3], "database": item_row[4], "user": item_row[5], "password": item_row[6], "port": item_row[7], "db_path": item_row[8]}
                    item_item.setData(conn_data, Qt.ItemDataRole.UserRole)
                    item_item.setData("connection", Qt.ItemDataRole.UserRole + 1)
                    subcat_item.appendRow(item_item)
                cat_item.appendRow(subcat_item)
            self.model_connections.appendRow(cat_item)
        conn.close()

    def item_clicked(self, index):
        item = self.model_connections.itemFromIndex(index)
        if self.get_item_depth(item) == 3:
            self.statusBar().showMessage(f"Selected: {item.text()}", 3000)
            self.load_schema_for_selected_connection(index)

    def get_item_depth(self, item):
        depth = 0
        while item:
            item = item.parent()
            depth += 1
        return depth
    
    def show_context_menu(self, pos):
        index = self.tree_connections.indexAt(pos)
        if not index.isValid():
            return

        item = self.model_connections.itemFromIndex(index)
        depth = self.get_item_depth(item)

        menu = QMenu()

        if depth == 1:  # Category
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)

            delete = QAction("Delete Category", self)
            delete.triggered.connect(lambda: self.delete_category(item))
            menu.addAction(delete)

        elif depth == 2:  # Subcategory (Group)
            subcat_name = item.text().lower()
            subcat_id = item.data(Qt.ItemDataRole.UserRole) 
            parent_category_name = item.parent().text().lower() if item.parent() else ""
            
            delete = QAction("Delete Group", self)
            delete.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete)
            menu.addSeparator()

            if "postgresql" in subcat_name:
                add_pg_action = QAction("New PostgreSQL Connection Here", self)
                add_pg_action.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id))
                menu.addAction(add_pg_action)
            elif "sqlite" in subcat_name:
                add_sqlite_action = QAction("New SQLite Connection Here", self)
                add_sqlite_action.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id))
                menu.addAction(add_sqlite_action)
            elif "oracle" in subcat_name and oracledb: # Corrected check
                add_oracle_action = QAction("New Oracle Connection Here", self)
                add_oracle_action.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id))
                menu.addAction(add_oracle_action)
            else:
                if "postgresql" in parent_category_name:
                    add_pg_action_context = QAction("New PostgreSQL Connection Here", self)
                    add_pg_action_context.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_pg_action_context)
                elif "sqlite" in parent_category_name:
                    add_sqlite_action_context = QAction("New SQLite Connection Here", self)
                    add_sqlite_action_context.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_sqlite_action_context)
                elif "oracle" in parent_category_name and oracledb: # Corrected check
                    add_oracle_action_context = QAction("New Oracle Connection Here", self)
                    add_oracle_action_context.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_oracle_action_context)
                else:
                    add_connection_menu_context = QMenu("New Connection", self)
                    add_pg_action_context = QAction("PostgreSQL Connection", self)
                    add_pg_action_context.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id))
                    add_connection_menu_context.addAction(add_pg_action_context)

                    add_sqlite_action_context = QAction("SQLite Connection", self)
                    add_sqlite_action_context.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id))
                    add_connection_menu_context.addAction(add_sqlite_action_context)

                    if oracledb: # Corrected check
                        add_oracle_action_context = QAction("Oracle Connection", self)
                        add_oracle_action_context.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id))
                        add_connection_menu_context.addAction(add_oracle_action_context)
                    
                    menu.addMenu(add_connection_menu_context)

        elif depth == 3:  # Item (Connection)
            edit_action = QAction("Edit Connection", self)
            edit_action.triggered.connect(lambda: self.edit_connection(item))
            menu.addAction(edit_action)
            
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self._delete_connection_from_tree(item)) # Calls the common delete function
            menu.addAction(delete)

        menu.exec(self.tree_connections.viewport().mapToGlobal(pos))

    def _delete_connection_from_tree(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        conn_id = conn_data.get("id")
        if conn_id is None:
            QMessageBox.warning(self, "Delete Connection", "No connection ID found to delete.")
            return
        if QMessageBox.question(self, "Delete Connection", f"Delete connection '{item.text()}' permanently?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        conn = sqlite.connect("hierarchy.db")
        c = conn.cursor()
        c.execute("DELETE FROM items WHERE id=?", (conn_id,))
        conn.commit()
        conn.close()
        self.load_data()
        for i in range(self.tab_widget.count()):
            self.load_joined_items(self.tab_widget.widget(i).findChild(QComboBox, "db_combo_box"))
        self.statusBar().showMessage(f"Connection '{item.text()}' deleted.", 3000)

    def delete_category(self, item):
        category_id = item.data(Qt.ItemDataRole.UserRole)
        category_name = item.text()
        if QMessageBox.question(self, "Delete Category", f"Are you sure you want to delete category '{category_name}' and all its subcategories and connections?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                # Delete items (connections) first
                c.execute("DELETE FROM items WHERE subcategory_id IN (SELECT id FROM subcategories WHERE category_id=?)", (category_id,))
                # Then delete subcategories
                c.execute("DELETE FROM subcategories WHERE category_id=?", (category_id,))
                # Finally, delete the category
                c.execute("DELETE FROM categories WHERE id=?", (category_id,))
                conn.commit()
                self.load_data()
                for i in range(self.tab_widget.count()):
                    self.load_joined_items(self.tab_widget.widget(i).findChild(QComboBox, "db_combo_box"))
                self.statusBar().showMessage(f"Category '{category_name}' and its contents deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Failed to delete category: {e}")
            finally:
                conn.close()

    def delete_subcategory(self, item):
        subcategory_id = item.data(Qt.ItemDataRole.UserRole)
        subcategory_name = item.text()
        if QMessageBox.question(self, "Delete Group", f"Are you sure you want to delete group '{subcategory_name}' and all its connections?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                # Delete items (connections) first
                c.execute("DELETE FROM items WHERE subcategory_id=?", (subcategory_id,))
                # Then delete the subcategory
                c.execute("DELETE FROM subcategories WHERE id=?", (subcategory_id,))
                conn.commit()
                self.load_data()
                for i in range(self.tab_widget.count()):
                    self.load_joined_items(self.tab_widget.widget(i).findChild(QComboBox, "db_combo_box"))
                self.statusBar().showMessage(f"Group '{subcategory_name}' and its contents deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Failed to delete group: {e}")
            finally:
                conn.close()

    def delete_item(self, item):
        # This function now simply calls the common _delete_connection_from_tree
        self._delete_connection_from_tree(item)

    def add_category(self):
        name, ok = QInputDialog.getText(self, "New Category", "Category name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
                conn.commit()
                self.load_data()
            except sqlite.IntegrityError: QMessageBox.warning(self, "Duplicate Name", f"Category '{name}' already exists.")
            finally: conn.close()

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)", (name, parent_item.data(Qt.ItemDataRole.UserRole)))
                conn.commit()
                self.load_data()
            except sqlite.IntegrityError: QMessageBox.warning(self, "Duplicate Name", f"Group '{name}' already exists in this category.")
            finally: conn.close()

    def _insert_connection_details(self, details, target_subcat_id=None):
        if target_subcat_id is None:
            _, target_subcat_id = self.find_or_create_aiven_category_and_group()
            if not target_subcat_id:
                QMessageBox.critical(self, "Error", "Could not find or create a default group for connections.")
                return False

        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO items (subcategory_id, name, connection_type, host, database, user, password, port, db_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (target_subcat_id, details["name"], details["connection_type"], details["host"], details["database"], details["user"], details["password"], details["port"], details["db_path"]))
            conn.commit()
            self.load_data()
            for i in range(self.tab_widget.count()):
                self.load_joined_items(self.tab_widget.widget(i).findChild(QComboBox, "db_combo_box"))
            self.statusBar().showMessage(f"Connection '{details['name']}' added.", 3000)
            return True
        except sqlite.IntegrityError:
            QMessageBox.warning(self, "Duplicate Name", f"Connection '{details['name']}' already exists.")
            return False
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to save connection details: {e}")
            return False
        finally:
            conn.close()

    def _update_connection_details(self, connection_id, details):
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        try:
            c.execute("UPDATE items SET name=?, connection_type=?, host=?, database=?, user=?, password=?, port=?, db_path=? WHERE id=?",
                      (details["name"], details["connection_type"], details["host"], details["database"], details["user"], details["password"], details["port"], details["db_path"], connection_id))
            conn.commit()
            self.load_data()
            for i in range(self.tab_widget.count()):
                self.load_joined_items(self.tab_widget.widget(i).findChild(QComboBox, "db_combo_box"))
            self.statusBar().showMessage(f"Connection '{details['name']}' updated.", 3000)
            return True
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to update connection details: {e}")
            return False
        finally:
            conn.close()

    def find_or_create_aiven_category_and_group(self):
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        c.execute("SELECT id FROM categories WHERE name='AIVEN'")
        aiven_cat_id = c.fetchone()
        if not aiven_cat_id:
            c.execute("INSERT INTO categories (name) VALUES ('AIVEN')")
            conn.commit()
            aiven_cat_id = c.lastrowid
        else:
            aiven_cat_id = aiven_cat_id[0]

        c.execute("SELECT id FROM subcategories WHERE name='AIVEN_group' AND category_id=?", (aiven_cat_id,))
        aiven_group_id = c.fetchone()
        if not aiven_group_id:
            c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)", ('AIVEN_group', aiven_cat_id))
            conn.commit()
            aiven_group_id = c.lastrowid
        else:
            aiven_group_id = aiven_group_id[0]
        conn.close()
        return aiven_cat_id, aiven_group_id

    def show_new_postgresql_connection_dialog(self, initial_parent_subcat_id=None):
        dialog = PostgreSQLConnectionDialog(self, initial_parent_subcat_id)
        dialog.exec()

    def show_new_sqlite_connection_dialog(self, initial_parent_subcat_id=None):
        dialog = SQLiteConnectionDialog(self, initial_parent_subcat_id)
        dialog.exec()

    def show_new_oracle_connection_dialog(self, initial_parent_subcat_id=None):
        dialog = OracleConnectionDialog(self, initial_parent_subcat_id)
        dialog.exec()

    def edit_connection(self, item):
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        conn_type = conn_data.get("connection_type")
        dialog = None
        if conn_type == "PostgreSQL":
            dialog = PostgreSQLConnectionDialog(self)
        elif conn_type == "SQLite":
            dialog = SQLiteConnectionDialog(self)
        elif conn_type == "Oracle":
            dialog = OracleConnectionDialog(self)

        if dialog:
            dialog._populate_fields(conn_data)
            dialog.current_connection_id = conn_data.get("id")
            dialog._update_button_states()
            dialog.exec()

    def load_schema_for_selected_connection(self, index):
        self.model_schema.clear()
        self.model_schema.setHorizontalHeaderLabels(['Name', 'Type'])
        item = self.model_connections.itemFromIndex(index)
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        conn_obj = None
        try:
            conn_type = conn_data["connection_type"]
            if conn_type == "SQLite":
                conn_obj = sqlite.connect(conn_data["db_path"])
                cursor = conn_obj.cursor()
                cursor.execute("SELECT name, type FROM sqlite_master WHERE type='table' OR type='view';")
                for name, type_val in cursor.fetchall():
                    item_name = QStandardItem(name)
                    item_type = QStandardItem(type_val.upper())
                    self.model_schema.appendRow([item_name, item_type])
            elif conn_type == "PostgreSQL":
                conn_obj = psycopg2.connect(host=conn_data["host"], database=conn_data["database"], user=conn_data["user"], password=conn_data.get("password", ""), port=int(conn_data["port"]))
                cursor = conn_obj.cursor()
                cursor.execute("""
                    SELECT n.nspname AS schema_name, c.relname AS table_name,
                           CASE c.relkind
                               WHEN 'r' THEN 'TABLE'
                               WHEN 'v' THEN 'VIEW'
                               WHEN 'm' THEN 'MATERIALIZED VIEW'
                               ELSE c.relkind::text
                           END AS object_type
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE c.relkind IN ('r', 'v', 'm')
                      AND n.nspname NOT LIKE 'pg_temp%'
                      AND n.nspname NOT LIKE 'pg_toast%'
                      AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                    ORDER BY n.nspname, c.relname;
                """)
                schemas = {}
                for schema_name, table_name, object_type in cursor.fetchall():
                    if schema_name not in schemas:
                        schema_item = QStandardItem(schema_name)
                        schema_item.setData("SCHEMA", Qt.ItemDataRole.UserRole + 1)
                        schemas[schema_name] = schema_item
                        self.model_schema.appendRow([schema_item, QStandardItem("SCHEMA")])

                    table_item = QStandardItem(table_name)
                    table_item.setData(object_type, Qt.ItemDataRole.UserRole + 1)
                    schemas[schema_name].appendRow([table_item, QStandardItem(object_type)])
            elif conn_type == "Oracle" and oracledb:
                conn_obj = oracledb.connect(user=conn_data["user"], password=conn_data.get("password", ""), dsn=f"{conn_data['host']}:{conn_data['port']}/{conn_data['database']}")
                cursor = conn_obj.cursor()
                cursor.execute("""
                    SELECT object_name, object_type FROM user_objects
                    WHERE object_type IN ('TABLE', 'VIEW')
                    ORDER BY object_type, object_name
                """)
                for name, type_val in cursor.fetchall():
                    item_name = QStandardItem(name)
                    item_type = QStandardItem(type_val.upper())
                    self.model_schema.appendRow([item_name, item_type])

        except Exception as e:
            QMessageBox.critical(self, "Schema Load Error", f"Failed to load schema:\n\n{e}")
        finally:
            if conn_obj:
                conn_obj.close()

    def load_joined_items(self, combo_box):
        combo_box.blockSignals(True)
        combo_box.clear()
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()
        c.execute("""
            SELECT
                i.name,
                i.connection_type,
                i.host,
                i.database,
                i.user,
                i.password,
                i.port,
                i.db_path,
                sub.name AS subcategory_name,
                cat.name AS category_name
            FROM items i
            JOIN subcategories sub ON i.subcategory_id = sub.id
            JOIN categories cat ON sub.category_id = cat.id
            ORDER BY cat.name, sub.name, i.name;
        """)
        for row in c.fetchall():
            item_name, conn_type, host, db, user, pw, port, db_path, subcat_name, cat_name = row
            display_name = f"{cat_name} -> {subcat_name} -> {item_name} "
            conn_data = {
                "connection_type": conn_type,
                "host": host,
                "database": db,
                "user": user,
                "password": pw,
                "port": port,
                "db_path": db_path
            }
            combo_box.addItem(display_name, userData=conn_data)
        c.close()
        conn.close()
        combo_box.blockSignals(False)


    def insert_schema_item_into_query_editor(self, index):
        item = self.model_schema.itemFromIndex(index)
        if not item: return
        item_name = item.text()
        current_tab = self.tab_widget.currentWidget()
        if current_tab:
            query_editor = current_tab.findChild(QTextEdit, "query_editor")
            if query_editor:
                item_type = self.model_schema.item(index.row(), 1).text()
                if item_type == "TABLE":
                    parent_index = index.parent()
                    if parent_index.isValid() and self.model_schema.item(parent_index.row(), 1).text() == "SCHEMA":
                        schema_name = self.model_schema.itemFromIndex(parent_index).text()
                        query_editor.textCursor().insertText(f'"{schema_name}"."{item_name}"')
                    else:
                        query_editor.textCursor().insertText(f'"{item_name}"')
                else:
                    query_editor.textCursor().insertText(item_name)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())