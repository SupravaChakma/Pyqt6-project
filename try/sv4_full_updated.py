import sys
import re
import psycopg2
import sqlite3 as sqlite
import os # Import os module for path checking
import oracledb


from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QLineEdit, QTextEdit, QComboBox, QTableView, QVBoxLayout, QWidget,
    QStatusBar, QToolBar, QSizePolicy, QPushButton, QInputDialog, QMessageBox,
    QMenu, QAbstractItemView, QDialog, QFormLayout, QDialogButtonBox, QStackedWidget,
    QFileDialog, QHBoxLayout
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem
from PyQt6.QtCore import Qt, QDir, QModelIndex


# --- Base Connection Dialog for common functionality ---

# --- Base Connection Dialog for common functionality ---
class BaseConnectionDialog(QDialog):
    """
    Creates a bottom button‑row with:
        • Create      – enabled when adding a NEW connection
        • Save        – enabled when editing an EXISTING connection
        • Test Connection
        • Cancel

    The dialog automatically toggles between Create and Save based on
    whether `self.current_connection_id` is None (new) or set (edit).
    """
    def __init__(self, main_window_instance, connection_type,
                 initial_parent_subcat_id=None, parent=None):
        super().__init__(parent)

        # --- basic state ----------------------------------------------------
        self.main_window = main_window_instance
        self.connection_type = connection_type
        self.current_connection_id = None  # ID of connection being edited
        self.initial_parent_subcat_id = initial_parent_subcat_id

        self.setWindowTitle(f"{self.connection_type} Connection")
        self.setMinimumWidth(420)

        # --- layout skeleton ------------------------------------------------
        self.form_layout = QFormLayout()            # subclass‑specific fields
        self.main_layout = QVBoxLayout(self)

        # --- Existing connections combo + load / delete --------------------
        self.existing_connections_layout = QHBoxLayout()
        self.existing_connections_combo = QComboBox(self)
        self.existing_connections_combo.setPlaceholderText(
            "Select existing connection"
        )
        self.existing_connections_combo.currentIndexChanged.connect(
            self._load_selected_connection_for_editing
        )

        self.load_button = QPushButton("Load", self)
        self.load_button.clicked.connect(
            self._load_selected_connection_for_editing_explicit
        )
        self.delete_button = QPushButton("Delete", self)
        self.delete_button.clicked.connect(self._delete_selected_connection)

        for w in (self.existing_connections_combo,
                  self.load_button,
                  self.delete_button):
            self.existing_connections_layout.addWidget(w)
        self.main_layout.addLayout(self.existing_connections_layout)

        # --- Connection Name (always present) ------------------------------
        self.name_input = QLineEdit(self)
        self.form_layout.addRow("Connection Name:", self.name_input)

        # --- Button row -----------------------------------------------------
        self.buttons = QDialogButtonBox(Qt.Orientation.Horizontal, self)

        # Standard Cancel
        self.cancel_button = self.buttons.addButton(
            QDialogButtonBox.StandardButton.Cancel
        )
        self.cancel_button.clicked.connect(self.reject)

        # Custom buttons
        self.create_button = self.buttons.addButton(
            "Create", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.save_button = self.buttons.addButton(
            "Save", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.test_button = self.buttons.addButton(
            "Test Connection", QDialogButtonBox.ButtonRole.ActionRole
        )

        self.create_button.clicked.connect(self.accept)
        self.save_button.clicked.connect(self.accept)
        self.test_button.clicked.connect(self.test_connection)

        # Assemble layouts
        self.main_layout.addLayout(self.form_layout)
        self.main_layout.addWidget(self.buttons)

        # signals & initialisation
        self.name_input.textChanged.connect(self._on_name_input_changed)

        self.load_existing_connections()
        self._update_button_states()

    # ===== Helper methods ===================================================

    def load_existing_connections(self):
        """Populate combo with saved connections of this type."""
        self.existing_connections_combo.blockSignals(True)
        self.existing_connections_combo.clear()
        self.existing_connections_combo.addItem("")  # empty item = new
        conn = sqlite.connect("hierarchy.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name FROM items WHERE connection_type=? ORDER BY name;",
            (self.connection_type,)
        )
        for cid, cname in cursor.fetchall():
            self.existing_connections_combo.addItem(cname, cid)
        cursor.close()
        conn.close()
        self.existing_connections_combo.blockSignals(False)

    # ---------- UI state helpers -------------------------------------------
    def _update_button_states(self):
        if self.current_connection_id is None:
            # adding new
            self.create_button.setEnabled(True)
            self.save_button.setEnabled(False)
        else:
            # editing existing
            self.create_button.setEnabled(False)
            self.save_button.setEnabled(True)

        has_selection = self.existing_connections_combo.currentIndex() > 0
        self.load_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    def _on_name_input_changed(self):
        if not self.name_input.text():
            self.current_connection_id = None
        self._update_button_states()

    # ---------- Load / delete helpers ---------------------------------------
    def _load_selected_connection_for_editing_explicit(self):
        self._load_selected_connection_for_editing(
            self.existing_connections_combo.currentIndex())

    def _load_selected_connection_for_editing(self, index):
        if index <= 0:
            # new connection
            self.current_connection_id = None
            self.clear_fields()
            self._update_button_states()
            return
        conn_id = self.existing_connections_combo.itemData(index)
        if conn_id is None:
            return
        conn = sqlite.connect("hierarchy.db")
        c = conn.cursor()
        c.execute("""SELECT name, host, database, user, password,
                             port, db_path FROM items WHERE id=?""", (conn_id,))
        row = c.fetchone()
        c.close()
        conn.close()
        if not row:
            return
        self.current_connection_id = conn_id
        data = {
            "name": row[0],
            "host": row[1],
            "database": row[2],
            "user": row[3],
            "password": row[4],
            "port": row[5],
            "db_path": row[6],
        }
        self._populate_fields(data)
        self._update_button_states()

    def _delete_selected_connection(self):
        if self.current_connection_id is None:
            QMessageBox.warning(self, "Delete Connection",
                                "No connection selected to delete.")
            return
        if QMessageBox.question(
            self, "Delete Connection",
            "Delete selected connection permanently?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) != QMessageBox.StandardButton.Yes:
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

    # ---------- stubs for subclass override --------------------------------
    def clear_fields(self):
        """Subclass should clear its specific widgets."""
        self.name_input.clear()

    def _populate_fields(self, data: dict):
        """Subclass should populate its specific widgets."""
        pass

    def get_connection_details(self):
        """Subclass should return dict of details or None on validation failure."""
        return {}

    def test_connection(self):
        QMessageBox.information(self, "Test", "Test connection not implemented.")

    # ---------- accept overrides to Create / Save ---------------------------
    def accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Connection name is required.")
            return
        details = self.get_connection_details()
        if details is None:
            return  # subclass validation failed
        if self.current_connection_id is None:
            # Create new
            self.main_window._insert_connection_details(
                details, self.initial_parent_subcat_id)
        else:
            # Save existing
            self.main_window._update_connection_details(
                self.current_connection_id, details)
        super().accept()

class PostgreSQLConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "PostgreSQL", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage PostgreSQL Connections")
        
        # PostgreSQL specific fields
        self.host_input = QLineEdit(self)
        self.database_input = QLineEdit(self)
        self.user_input = QLineEdit(self)
        self.password_input = QLineEdit(self)
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.port_input = QLineEdit(self)
        self.port_input.setText("5432")

        # Add to form layout
        self.form_layout.insertRow(2, "Host:", self.host_input)
        self.form_layout.insertRow(3, "Database:", self.database_input)
        self.form_layout.insertRow(4, "User:", self.user_input)
        self.form_layout.insertRow(5, "Password:", self.password_input)
        self.form_layout.insertRow(6, "Port:", self.port_input)


    def clear_fields(self):
        super().clear_fields()
        self.host_input.clear()
        self.database_input.clear()
        self.user_input.clear()
        self.password_input.clear()
        self.port_input.setText("5432")

    def _populate_fields(self, data):
        self.name_input.setText(data.get("name", ""))
        self.host_input.setText(data.get("host", ""))
        self.database_input.setText(data.get("database", ""))
        self.user_input.setText(data.get("user", ""))
        self.password_input.setText(data.get("password", ""))
        self.port_input.setText(str(data.get("port", 5432)))

    def test_connection(self):
        host = self.host_input.text()
        database = self.database_input.text()
        user = self.user_input.text()
        password = self.password_input.text()
        port = self.port_input.text()

        if not all([host, database, user, port]):
            QMessageBox.warning(self, "Missing Information", "Please fill all PostgreSQL connection details for testing.")
            return
        try:
            psycopg2.connect(host=host, database=database, user=user, password=password, port=int(port)).close()
            QMessageBox.information(self, "Connection Test", "PostgreSQL connection successful!")
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
        except psycopg2.OperationalError as op_err:
            QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to PostgreSQL:\n\n{op_err}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An unexpected error occurred during connection test: {e}")

    def get_connection_details(self):
        try:
            port = int(self.port_input.text())
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
            return None # Indicate invalid data
            
        return {
            "name": self.name_input.text(),
            "connection_type": "PostgreSQL",
            "host": self.host_input.text(),
            "database": self.database_input.text(),
            "user": self.user_input.text(),
            "password": self.password_input.text(),
            "port": port,
            "db_path": None
        }

class SQLiteConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "SQLite", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage SQLite Connections")
        
        # SQLite specific fields
        self.sqlite_path_hbox = QHBoxLayout()
        self.db_path_input = QLineEdit(self)
        self.sqlite_path_hbox.addWidget(self.db_path_input)
        self.browse_button = QPushButton("Browse...", self)
        self.browse_button.clicked.connect(self.browse_sqlite_path)
        self.sqlite_path_hbox.addWidget(self.browse_button)

        # Add to form layout
        self.form_layout.insertRow(2, "Database Path:", self.sqlite_path_hbox)


    def clear_fields(self):
        super().clear_fields()
        self.db_path_input.clear()

    def _populate_fields(self, data):
        self.name_input.setText(data.get("name", ""))
        self.db_path_input.setText(data.get("db_path", ""))

    def browse_sqlite_path(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select SQLite Database", 
                                                    QDir.homePath(), "SQLite Database Files (*.db *.sqlite *.sqlite3);;All Files (*)")
        if file_path:
            self.db_path_input.setText(file_path)

    def test_connection(self):
        db_path = self.db_path_input.text()
        if not db_path:
            QMessageBox.warning(self, "Missing Information", "Please provide a SQLite database path for testing.")
            return
        try:
            sqlite.connect(db_path).close()
            QMessageBox.information(self, "Connection Test", "SQLite connection path is valid.")
        except Exception as e:
            QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to SQLite:\n\n{e}")

    def get_connection_details(self):
        return {
            "name": self.name_input.text(),
            "connection_type": "SQLite",
            "db_path": self.db_path_input.text(),
            "host": None, "database": None, "user": None, "password": None, "port": None
        }

class OracleConnectionDialog(BaseConnectionDialog):
    def __init__(self, main_window_instance, initial_parent_subcat_id=None, parent=None):
        super().__init__(main_window_instance, "Oracle", initial_parent_subcat_id, parent)
        self.setWindowTitle("Manage Oracle Connections")
        
        # Oracle specific fields
        self.user_input = QLineEdit(self)
        self.password_input = QLineEdit(self)
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.host_input = QLineEdit(self)
        self.port_input = QLineEdit(self)
        self.port_input.setText("1521")
        self.service_name_input = QLineEdit(self)

        # Add to form layout
        self.form_layout.insertRow(2, "User:", self.user_input)
        self.form_layout.insertRow(3, "Password:", self.password_input)
        self.form_layout.insertRow(4, "Host:", self.host_input)
        self.form_layout.insertRow(5, "Port:", self.port_input)
        self.form_layout.insertRow(6, "Service Name/SID:", self.service_name_input)


    def clear_fields(self):
        super().clear_fields()
        self.user_input.clear()
        self.password_input.clear()
        self.host_input.clear()
        self.port_input.setText("1521")
        self.service_name_input.clear()

    def _populate_fields(self, data):
        self.name_input.setText(data.get("name", ""))
        self.user_input.setText(data.get("user", ""))
        self.password_input.setText(data.get("password", ""))
        self.host_input.setText(data.get("host", ""))
        self.port_input.setText(str(data.get("port", 1521)))
        self.service_name_input.setText(data.get("database", "")) # 'database' field stores service_name/SID

    def test_connection(self):
        if oracledb is None:
            QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed. Please install it to connect to Oracle databases for testing.")
            return

        user = self.user_input.text()
        password = self.password_input.text()
        host = self.host_input.text()
        port = self.port_input.text()
        service_name = self.service_name_input.text()

        if not all([user, host, port, service_name]):
            QMessageBox.warning(self, "Missing Information", "Please fill all Oracle connection details (User, Host, Port, Service Name/SID) for testing.")
            return
        
        try:
            port_int = int(port)
            dsn = f"{host}:{port_int}/{service_name}"
            conn = oracledb.connect(user=user, password=password, dsn=dsn)
            conn.close()
            QMessageBox.information(self, "Connection Test", "Oracle connection successful!")
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
        except oracledb.Error as e:
            QMessageBox.critical(self, "Connection Test Failed", f"Failed to connect to Oracle:\n\n{e}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An unexpected error occurred during connection test: {e}")

    def get_connection_details(self):
        try:
            port = int(self.port_input.text())
        except ValueError:
            QMessageBox.critical(self, "Input Error", "Port must be a valid integer.")
            return None
            
        return {
            "name": self.name_input.text(),
            "connection_type": "Oracle",
            "host": self.host_input.text(),
            "database": self.service_name_input.text(),
            "user": self.user_input.text(),
            "password": self.password_input.text(),
            "port": port,
            "db_path": None
        }


# --- Main Application Window ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SQL Database Explorer")
        self.setGeometry(100, 100, 1000, 750)

        # Initialize components
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()

        # Main horizontal splitter for left panel (connections/schema) and right panel (tabs)
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        # Add a status bar as footer
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # --- Left Panel ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Top Left: Database Hierarchy (Connections) Tree View
        self.tree_connections = QTreeView()
        self.tree_connections.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree_connections.customContextMenuRequested.connect(self.show_context_menu)
        self.tree_connections.clicked.connect(self.item_clicked) # Schema loads on single click now
        self.tree_connections.doubleClicked.connect(self.item_double_clicked)
        self.tree_connections.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        self.model_connections = QStandardItemModel()
        self.model_connections.setHorizontalHeaderLabels(['Object Explorer'])
        self.tree_connections.setModel(self.model_connections)
        self.load_data() # Load connection hierarchy from hierarchy.db

        # Bottom Left: Database Schema Explorer Tree View
        self.tree_schema = QTreeView()
        self.model_schema = QStandardItemModel()
        self.model_schema.setHorizontalHeaderLabels(['Name', 'Type']) # Two headers for Name and Type
        self.tree_schema.setModel(self.model_schema)
        self.tree_schema.doubleClicked.connect(self.insert_schema_item_into_query_editor) # Double-click to insert

        # Vertical splitter for left panel to separate connections and schema trees
        vertical_splitter_left = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter_left.addWidget(self.tree_connections)
        vertical_splitter_left.addWidget(self.tree_schema)
        left_layout.addWidget(vertical_splitter_left)

        # Set initial splitter proportions for left panel
        vertical_splitter_left.setSizes([300, 300]) # Adjust as needed

        main_splitter.addWidget(left_panel)
        # --- End of Left Panel ---

        # --- Right Panel - Tab Widget with "New" button ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.worksheet_counter = 1

        add_tab_btn = QPushButton("New")
        add_tab_btn.clicked.connect(self.add_tab)
        self.tab_widget.setCornerWidget(add_tab_btn)

        main_splitter.addWidget(self.tab_widget)
        self.add_tab()  # Add an initial tab when the application starts

        # Set initial splitter proportions for main splitter (left panel vs right panel)
        main_splitter.setSizes([250, 750])

    def _create_actions(self):
        """Defines actions for menu."""
        # self.exit_action = QAction(QIcon(""), "Exit", self)
        # self.exit_action.triggered.connect(self.close)

        # self.execute_action = QAction(QIcon(""), "Execute", self)
        # self.execute_action.triggered.connect(self.execute_query)
        self.exit_action = QAction(QIcon("assets/exit_icon.png"), "Exit", self)
        self.exit_action.triggered.connect(self.close)
        self.execute_action = QAction(
            QIcon("assets/execute_icon.png"), "Execute", self)
        self.execute_action.triggered.connect(self.execute_query)

        self.add_category_action = QAction("Add New Category", self)
        self.add_category_action.triggered.connect(self.add_category)

        # Individual actions for each connection type, now directly used in menus/toolbars
        self.new_pg_connection_action = QAction(QIcon(""), "New PostgreSQL Connection", self)
        self.new_pg_connection_action.triggered.connect(lambda: self.show_new_postgresql_connection_dialog())

        self.new_sqlite_connection_action = QAction(QIcon(""), "New SQLite Connection", self)
        self.new_sqlite_connection_action.triggered.connect(lambda: self.show_new_sqlite_connection_dialog())
        
        self.new_oracle_connection_action = QAction(QIcon(""), "New Oracle Connection", self)
        self.new_oracle_connection_action.triggered.connect(lambda: self.show_new_oracle_connection_dialog())

        # # Action for managing connections (remains for central management)
        # self.manage_connections_action = QAction(QIcon(""), "Manage All Connections...", self)
        # self.manage_connections_action.triggered.connect(self.show_manage_connections_dialog)

    def _create_menu(self):
        """Creates the application's menu bar."""
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        file_menu.addSeparator() # Add separator
        file_menu.addAction(self.add_category_action)
        file_menu.addAction(self.new_pg_connection_action)
        file_menu.addAction(self.new_sqlite_connection_action)
        if oracledb is not None:
            file_menu.addAction(self.new_oracle_connection_action)
        file_menu.addSeparator() # Add separator
        # file_menu.addAction(self.manage_connections_action) # Add manage connections action

        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)

        about_menu = menubar.addMenu("&About")
        # about_menu.addAction(self.about_action) # Placeholder for an about action

    def _create_centered_toolbar(self):
        """Creates the application's toolbar with centered actions."""
        toolbar = QToolBar("Main Toolbar")
        left_spacer = QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        toolbar.addWidget(left_spacer)
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        
        # Directly add individual new connection actions to the toolbar
        # toolbar.addAction(self.new_pg_connection_action)
        # toolbar.addAction(self.new_sqlite_connection_action)
        if oracledb is not None:
            toolbar.addAction(self.new_oracle_connection_action)
        
        toolbar.addWidget(right_spacer)
        self.addToolBar(toolbar)

    def add_tab(self):
        """Adds a new worksheet tab to the tab widget."""
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        # Dropdown to select database connection for the current tab
        db_combo_box = QComboBox()
        db_combo_box.setObjectName("db_combo_box")
        layout.addWidget(db_combo_box)
        self.load_joined_items(db_combo_box) # Populate the combobox

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        # Text editor for SQL queries
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        vertical_splitter.addWidget(text_edit)

        # Table view for query results
        table_view = QTableView()
        table_view.setObjectName("result_table")
        vertical_splitter.addWidget(table_view)

        vertical_splitter.setSizes([300, 300]) # Initial split for query editor and result table
        layout.addWidget(vertical_splitter)

        tab_content.setLayout(layout)
        index = self.tab_widget.addTab(tab_content, f"Worksheet {self.worksheet_counter}")
        self.tab_widget.setCurrentIndex(index)
        self.worksheet_counter += 1

    def close_tab(self, index):
        """Closes a tab, preventing the last tab from being closed."""
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)

    def load_data(self):
        """Loads connection hierarchy (categories, subcategories, items) into self.model_connections."""
        self.model_connections.clear()
        self.model_connections.setHorizontalHeaderLabels(["Object Explorer"])

        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()

        # Load categories
        c.execute("SELECT * FROM categories")
        categories = c.fetchall()

        for cat in categories:
            cat_item = QStandardItem(cat[1])
            cat_item.setData(cat[0], Qt.ItemDataRole.UserRole) # Store category ID
            cat_item.setData("category", Qt.ItemDataRole.UserRole + 1) # Store item type for context menu

            # Load subcategories for the current category
            c.execute("SELECT * FROM subcategories WHERE category_id=?", (cat[0],))
            subcats = c.fetchall()

            for subcat in subcats:
                subcat_item = QStandardItem(subcat[1])
                subcat_item.setData(subcat[0], Qt.ItemDataRole.UserRole) # Store subcategory ID
                subcat_item.setData("subcategory", Qt.ItemDataRole.UserRole + 1) # Store item type

                # Load connection items for the current subcategory
                c.execute("SELECT id, name, connection_type, host, database, user, password, port, db_path FROM items WHERE subcategory_id=?", (subcat[0],))
                items = c.fetchall()

                for item_row in items:
                    item_item = QStandardItem(item_row[1]) # Connection name
                    # Store all connection details as UserRole data
                    conn_data = {
                        "id": item_row[0],
                        "name": item_row[1],
                        "connection_type": item_row[2], # New: Store connection type
                        "host": item_row[3],
                        "database": item_row[4],
                        "user": item_row[5],
                        "password": item_row[6],
                        "port": item_row[7],
                        "db_path": item_row[8] # For SQLite connections
                    }
                    item_item.setData(conn_data, Qt.ItemDataRole.UserRole)
                    item_item.setData("connection", Qt.ItemDataRole.UserRole + 1) # Store item type
                    subcat_item.appendRow(item_item)

                cat_item.appendRow(subcat_item)

            self.model_connections.appendRow(cat_item)

        conn.close()

    def item_clicked(self, index):
        """
        Handles single-click events on items in the connections tree view.
        Loads the schema for connection items and updates the active tab's combo box.
        """
        item = self.model_connections.itemFromIndex(index)
        depth = self.get_item_depth(item)
        item_text = item.text()
        item_type = item.data(Qt.ItemDataRole.UserRole + 1) # Retrieve the custom stored type

        if depth == 3: # Item (connection) clicked
            selected_name = item.text()
            current_tab = self.tab_widget.currentWidget()
            if current_tab:
                combo_box = current_tab.findChild(QComboBox, "db_combo_box")
                if combo_box:
                    # Find and set the index of the item that corresponds to the selected connection
                    for i in range(combo_box.count()):
                        conn_data_in_combo = combo_box.itemData(i, Qt.ItemDataRole.UserRole)
                        if conn_data_in_combo and conn_data_in_combo.get("name") == selected_name:
                            combo_box.setCurrentIndex(i)
                            break
                    self.status.showMessage(f"Selected: {selected_name}", 3000)
            # Load schema for the selected connection on single click
            self.load_schema_for_selected_connection(index)
        elif depth == 1 and item_type == "category":
            self.status.showMessage(f"Clicked on category: {item_text}", 2000)
        elif depth == 2 and item_type == "subcategory":
            self.status.showMessage(f"Clicked on group: {item_text}", 2000)

    def item_double_clicked(self, index: QModelIndex):
        """Handles double-click events on items in the connections tree view."""
        # Currently, single-click handles schema loading. This can be extended for other actions.
        item = self.model_connections.itemFromIndex(index)
        depth = self.get_item_depth(item)
        if depth == 3:
            # print(f"Double-clicked on connection: {item.text()}") # Removed print
            pass

    def get_item_depth(self, item):
        """Calculates the depth of an item in the tree view."""
        depth = 0
        while item is not None:
            item = item.parent()
            depth += 1
        return depth

    def show_context_menu(self, pos):
        """Displays a context menu based on the clicked item type in the connections tree."""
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
            subcat_id = item.data(Qt.ItemDataRole.UserRole) # Get subcategory ID
            parent_category_name = item.parent().text().lower() if item.parent() else "" # Get parent category name
            
            delete = QAction("Delete Group", self)
            delete.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete)
            menu.addSeparator()

            # Conditionally add New Connection options based on subcategory name first
            if "postgresql" in subcat_name:
                add_pg_action = QAction("New PostgreSQL Connection Here", self)
                add_pg_action.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id)) # Pass ID
                menu.addAction(add_pg_action)
            elif "sqlite" in subcat_name:
                add_sqlite_action = QAction("New SQLite Connection Here", self)
                add_sqlite_action.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id)) # Pass ID
                menu.addAction(add_sqlite_action)
            elif "oracle" in subcat_name and oracledb is not None:
                add_oracle_action = QAction("New Oracle Connection Here", self)
                add_oracle_action.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id)) # Pass ID
                menu.addAction(add_oracle_action)
            else:
                # If no specific type keyword in subcategory name, check parent category name
                if "postgresql" in parent_category_name:
                    add_pg_action_context = QAction("New PostgreSQL Connection Here", self)
                    add_pg_action_context.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_pg_action_context)
                elif "sqlite" in parent_category_name:
                    add_sqlite_action_context = QAction("New SQLite Connection Here", self)
                    add_sqlite_action_context.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_sqlite_action_context)
                elif "oracle" in parent_category_name and oracledb is not None:
                    add_oracle_action_context = QAction("New Oracle Connection Here", self)
                    add_oracle_action_context.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id))
                    menu.addAction(add_oracle_action_context)
                else:
                    # If neither subcategory nor parent category implies type, then offer the submenu
                    add_connection_menu_context = QMenu("New Connection", self)
                    add_pg_action_context = QAction("PostgreSQL Connection", self)
                    add_pg_action_context.triggered.connect(lambda: self.show_new_postgresql_connection_dialog(initial_parent_subcat_id=subcat_id))
                    add_connection_menu_context.addAction(add_pg_action_context)

                    add_sqlite_action_context = QAction("SQLite Connection", self)
                    add_sqlite_action_context.triggered.connect(lambda: self.show_new_sqlite_connection_dialog(initial_parent_subcat_id=subcat_id))
                    add_connection_menu_context.addAction(add_sqlite_action_context)

                    if oracledb is not None:
                        add_oracle_action_context = QAction("Oracle Connection", self)
                        add_oracle_action_context.triggered.connect(lambda: self.show_new_oracle_connection_dialog(initial_parent_subcat_id=subcat_id))
                        add_connection_menu_context.addAction(add_oracle_action_context)
                    
                    menu.addMenu(add_connection_menu_context)

        elif depth == 3:  # Item (Connection)
            edit_action = QAction("Edit Connection", self)
            edit_action.triggered.connect(lambda: self.edit_connection(item))
            menu.addAction(edit_action)
            
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)
            # Add an action to connect and load schema directly (redundant with single-click but can be useful)
            connect_action = QAction("Connect & Load Schema", self)
            connect_action.triggered.connect(lambda: self.load_schema_for_selected_connection(index))
            menu.addAction(connect_action)

        menu.exec(self.tree_connections.viewport().mapToGlobal(pos))

    def add_category(self):
        """Prompts for a new category name and adds it to the database."""
        name, ok = QInputDialog.getText(self, "New Category", "Category name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
                conn.commit()
                self.load_data()
                self.status.showMessage(f"Category '{name}' added.", 2000)
            except sqlite.IntegrityError:
                QMessageBox.warning(self, "Duplicate Name", f"Category '{name}' already exists.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not add category: {e}")
            finally:
                conn.close()

    def add_subcategory(self, parent_item):
        """Prompts for a new subcategory name and adds it under a parent category."""
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)",
                          (name, parent_item.data(Qt.ItemDataRole.UserRole)))
                conn.commit()
                self.load_data()
                self.status.showMessage(f"Group '{name}' added under '{parent_item.text()}'.", 2000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not add group: {e}")
            finally:
                conn.close()

    def find_or_create_aiven_category_and_group(self):
        """
        Ensures the 'aiven.io' category and 'My Connections' subcategory exist.
        Used when adding a new connection from the toolbar (no specific parent selected).
        """
        conn = sqlite.connect('hierarchy.db')
        c = conn.cursor()

        aiven_category_id = None
        aiven_group_id = None

        # Try to find "aiven.io" category
        c.execute("SELECT id FROM categories WHERE name = 'aiven.io'")
        result = c.fetchone()
        if result:
            aiven_category_id = result[0]
        else:
            # Create "aiven.io" category if it doesn't exist
            c.execute("INSERT INTO categories (name) VALUES (?)", ('aiven.io',))
            aiven_category_id = c.lastrowid
            conn.commit()
            self.status.showMessage("Created category: aiven.io", 2000)

        if aiven_category_id:
            # Try to find "My Connections" subcategory under aiven.io
            c.execute("SELECT id FROM subcategories WHERE name = 'My Connections' AND category_id = ?", (aiven_category_id,))
            result = c.fetchone()
            if result:
                aiven_group_id = result[0]
            else:
                # Create "My Connections" subcategory if it doesn't exist
                c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)", ('My Connections', aiven_category_id))
                aiven_group_id = c.lastrowid
                conn.commit()
                self.status.showMessage("Created group: My Connections under aiven.io", 2000)

        conn.close()
        # Reload the data in the UI to show newly created categories/subcategories
        self.load_data()
        return aiven_category_id, aiven_group_id

    def _insert_connection_details(self, details, target_subcat_id=None):
        """Helper to insert new connection details to hierarchy.db.
        If target_subcat_id is provided, connection is added to that subcategory.
        Otherwise, it's added to 'aiven.io' -> 'My Connections'.
        """
        try:
            actual_target_subcat_id = target_subcat_id

            if actual_target_subcat_id is None: # If no specific subcategory provided, use default
                _, actual_target_subcat_id = self.find_or_create_aiven_category_and_group()
                if not actual_target_subcat_id:
                    QMessageBox.critical(self, "Error", "Could not find or create a suitable group for the connection.")
                    return

            # --- NEW LOGIC: Type Mismatch Check if adding to a specific subcategory ---
            # This check only applies if target_subcat_id was explicitly provided (i.e., not the default group)
            if target_subcat_id is not None:
                conn_check = sqlite.connect('hierarchy.db')
                c_check = conn_check.cursor()
                c_check.execute("SELECT name FROM subcategories WHERE id = ?", (target_subcat_id,))
                subcat_name_tuple = c_check.fetchone()
                conn_check.close()

                if subcat_name_tuple:
                    subcat_name = subcat_name_tuple[0].lower()
                    expected_type = None
                    if "postgresql" in subcat_name:
                        expected_type = "PostgreSQL"
                    elif "sqlite" in subcat_name:
                        expected_type = "SQLite"
                    elif "oracle" in subcat_name and oracledb is not None:
                        expected_type = "Oracle"

                    if expected_type and details["connection_type"] != expected_type:
                        QMessageBox.warning(self, "Type Mismatch",
                                            f"Cannot add a {details['connection_type']} connection under a group implying {expected_type} connections ('{subcat_name_tuple[0]}'). "
                                            "Please choose a different group or use the main 'New Connection' options.")
                        return
            # --- END NEW LOGIC ---

            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()

            # Insert into items table
            c.execute("""
                INSERT INTO items (name, subcategory_id, connection_type, host, database, user, password, port, db_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (details["name"], actual_target_subcat_id, details["connection_type"],
                  details["host"], details["database"], details["user"],
                  details["password"], details["port"], details["db_path"]))
            
            conn.commit()
            
            # Special handling for SQLite: create example table if new file
            if details["connection_type"] == "SQLite" and details["db_path"]:
                db_path = details["db_path"]
                create_example_table = not os.path.exists(db_path) or os.path.getsize(db_path) == 0
                if create_example_table:
                    try:
                        sqlite_db_conn = sqlite.connect(db_path)
                        sqlite_db_cursor = sqlite_db_conn.cursor()
                        sqlite_db_cursor.execute("""
                            CREATE TABLE IF NOT EXISTS example_table (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                name TEXT NOT NULL,
                                value REAL
                            );
                        """)
                        sqlite_db_cursor.execute("INSERT INTO example_table (name, value) VALUES ('Sample1', 10.5);")
                        sqlite_db_cursor.execute("INSERT INTO example_table (name, value) VALUES ('Sample2', 20.0);")
                        sqlite_db_conn.commit()
                        sqlite_db_conn.close()
                        self.status.showMessage(f"SQLite database '{details['name']}' created with example_table.", 3000)
                    except Exception as sqlite_e:
                        QMessageBox.warning(self, "SQLite Init Warning", f"Could not initialize example_table in '{details['name']}': {sqlite_e}")
                        # print(f"Warning: Could not initialize example_table for SQLite DB at {db_path}: {sqlite_e}") # Removed print
                            
            conn.close()
            self.load_data() # Reload tree view for connection hierarchy

            # Update all existing comboboxes in open tabs with the new connection
            for i in range(self.tab_widget.count()):
                tab_content = self.tab_widget.widget(i)
                combo_box = tab_content.findChild(QComboBox, "db_combo_box")
                if combo_box:
                    self.load_joined_items(combo_box)

            self.status.showMessage(f"{details['connection_type']} connection '{details['name']}' added.", 3000)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not add connection: {e}")

    def _update_connection_details(self, connection_id, details):
        """Helper to update existing connection details in hierarchy.db."""
        try:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()

            c.execute("""
                UPDATE items
                SET name = ?, connection_type = ?, host = ?, database = ?, user = ?, password = ?, port = ?, db_path = ?
                WHERE id = ?
            """, (details["name"], details["connection_type"], details["host"],
                  details["database"], details["user"], details["password"],
                  details["port"], details["db_path"], connection_id))
            
            conn.commit()
            conn.close()
            self.load_data() # Reload tree view for connection hierarchy

            # Update all existing comboboxes in open tabs with the updated connection
            for i in range(self.tab_widget.count()):
                tab_content = self.tab_widget.widget(i)
                combo_box = tab_content.findChild(QComboBox, "db_combo_box")
                if combo_box:
                    self.load_joined_items(combo_box)

            self.status.showMessage(f"{details['connection_type']} connection '{details['name']}' updated.", 3000)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not update connection: {e}")


    def show_new_postgresql_connection_dialog(self, initial_parent_subcat_id=None):
        """Shows the PostgreSQL connection dialog for new or management."""
        dialog = PostgreSQLConnectionDialog(self, initial_parent_subcat_id, self) # Pass initial_parent_subcat_id
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data() # Reload main tree view after dialog closes

    def show_new_sqlite_connection_dialog(self, initial_parent_subcat_id=None):
        """Shows the SQLite connection dialog for new or management."""
        dialog = SQLiteConnectionDialog(self, initial_parent_subcat_id, self) # Pass initial_parent_subcat_id
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data() # Reload main tree view after dialog closes

    def show_new_oracle_connection_dialog(self, initial_parent_subcat_id=None):
        """Shows the Oracle connection dialog for new or management."""
        if oracledb is None:
            QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed. Please install it to connect to Oracle databases.")
            return

        dialog = OracleConnectionDialog(self, initial_parent_subcat_id, self) # Pass initial_parent_subcat_id
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data() # Reload main tree view after dialog closes

    def edit_connection(self, item):
        """Opens the appropriate connection dialog pre-populated for editing."""
        conn_data = item.data(Qt.ItemDataRole.UserRole)
        conn_type = conn_data.get("connection_type")

        dialog_class = None
        if conn_type == "PostgreSQL":
            dialog_class = PostgreSQLConnectionDialog
        elif conn_type == "SQLite":
            dialog_class = SQLiteConnectionDialog
        elif conn_type == "Oracle":
            if oracledb is None:
                QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed. Cannot edit Oracle connection.")
                return
            dialog_class = OracleConnectionDialog
        else:
            QMessageBox.warning(self, "Unknown Type", "Cannot edit: Unknown connection type.")
            return

        if dialog_class:
            # When editing, we don't pass initial_parent_subcat_id as it's an existing connection
            dialog = dialog_class(self, None, self) 
            # Select the item in the dialog's combobox and trigger loading
            index = dialog.existing_connections_combo.findData(conn_data["id"])
            if index != -1:
                dialog.existing_connections_combo.setCurrentIndex(index)
                # No need to call _load_selected_connection_for_editing explicitly here
                # because setCurrentIndex will emit currentIndexChanged signal which triggers it.

            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.load_data() # Reload main tree view after dialog closes


    def show_manage_connections_dialog(self):
        """Shows a dialog to manage (add, edit, delete) all connections (old centralized dialog)."""
        # This dialog is now somewhat redundant given the per-type management dialogs
        # but kept for broader overview if desired.
        # This dialog class (ManageConnectionsDialog) is not defined in the current code.
        # If this function is meant to be used, the ManageConnectionsDialog class would need to be implemented.
        QMessageBox.information(self, "Manage Connections", "This feature is under development or requires a specific dialog implementation.")
        # dialog = ManageConnectionsDialog(self) # Uncomment and implement if needed
        # dialog.exec()
        # self.load_data() # Reload main tree view after dialog closes


    def delete_category(self, item):
        """Deletes a category and all its associated subcategories and connections."""
        reply = QMessageBox.question(
            self, "Delete Category",
            f"This will delete the category '{item.text()}' and all its groups and connections. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            cat_id = item.data(Qt.ItemDataRole.UserRole)

            try:
                # SQLite FOREIGN KEYs with ON DELETE CASCADE should handle subcategories and items
                c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
                conn.commit()
                self.load_data()
                self.status.showMessage(f"Category '{item.text()}' deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not delete category: {e}")
            finally:
                conn.close()

    def delete_subcategory(self, item):
        """Deletes a subcategory (group) and all its associated connections."""
        reply = QMessageBox.question(
            self, "Delete Group",
            f"This will delete the group '{item.text()}' and all its connections. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole)

            try:
                # SQLite FOREIGN KEYs with ON DELETE CASCADE should handle items
                c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))
                conn.commit()
                self.load_data()
                self.status.showMessage(f"Group '{item.text()}' deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not delete group: {e}")
            finally:
                conn.close()

    def delete_item(self, item):
        """Deletes a specific connection item."""
        reply = QMessageBox.question(
            self, "Delete Connection",
            f"Are you sure you want to delete connection '{item.text()}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy.db')
            c = conn.cursor()
            item_data = item.data(Qt.ItemDataRole.UserRole)
            item_id = item_data.get("id")

            try:
                c.execute("DELETE FROM items WHERE id=?", (item_id,))
                conn.commit()
                self.load_data()
                self.status.showMessage(f"Connection '{item.text()}' deleted.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not delete connection: {e}")
            finally:
                conn.close()

    def execute_query(self):
        """Executes the SQL query in the current tab's query editor."""
        current_tab = self.tab_widget.currentWidget()
        if not current_tab:
            self.status.showMessage("No active tab to execute query.", 3000)
            return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        table_view = current_tab.findChild(QTableView, "result_table")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")

        selected_conn_name = db_combo_box.currentText().strip()
        query = query_editor.toPlainText().strip()

        # Check for 'select*' without space
        if re.search(r'(?i)\bselect\*', query):
            QMessageBox.critical(
                self,
                "Invalid Query",
                "Invalid query: 'SELECT *' must have a space between SELECT and *."
            )
            return

        if not selected_conn_name or not query:
            self.status.showMessage("Please select a database connection and enter a query.", 3000)
            return

        conn_obj = None # Will hold the database connection object
        cursor = None

        try:
            index = db_combo_box.currentIndex()
            conn_data = db_combo_box.itemData(index, Qt.ItemDataRole.UserRole)

            if not conn_data or not conn_data.get("connection_type"):
                QMessageBox.warning(self, "Missing Info", "No valid connection information found for the selected item.")
                return

            conn_type = conn_data["connection_type"]
            
            # --- CONNECTION TYPE DIFFERENTIATION LOGIC FOR QUERY EXECUTION ---
            if conn_type == "SQLite":
                # print(f"DEBUG: Executing query on SQLite: {conn_data['db_path']}") # Removed print
                conn_obj = sqlite.connect(conn_data["db_path"])
                cursor = conn_obj.cursor()
            elif conn_type == "PostgreSQL":
                # print(f"DEBUG: Executing query on PostgreSQL: {conn_data['name']}") # Removed print
                try:
                    conn_obj = psycopg2.connect(
                        host=conn_data["host"],
                        database=conn_data["database"],
                        user=conn_data["user"],
                        password=conn_data.get("password", ""),
                        port=int(conn_data["port"])
                    )
                    cursor = conn_obj.cursor()
                except psycopg2.OperationalError as op_err:
                    QMessageBox.critical(self, "Connection Error", f"Failed to connect to PostgreSQL:\n\n{op_err}")
                    self.status.showMessage(f"Connection error: {op_err}", 5000)
                    return
            elif conn_type == "Oracle":
                if oracledb is None:
                    QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed. Cannot execute query.")
                    return
                # print(f"DEBUG: Executing query on Oracle: {conn_data['name']}") # Removed print
                try:
                    dsn = f"{conn_data['host']}:{conn_data['port']}/{conn_data['database']}" # database field used for service_name/SID
                    conn_obj = oracledb.connect(
                        user=conn_data["user"],
                        password=conn_data.get("password", ""),
                        dsn=dsn
                    )
                    cursor = conn_obj.cursor()
                except oracledb.Error as ora_err:
                    QMessageBox.critical(self, "Connection Error", f"Failed to connect to Oracle:\n\n{ora_err}")
                    self.status.showMessage(f"Connection error: {ora_err}", 5000)
                    return
            else:
                QMessageBox.warning(self, "Missing Info", "Unknown connection type to establish a database connection.")
                return

            if conn_obj and cursor:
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
                    conn_obj.commit()

                self.status.showMessage("Query executed successfully", 3000)

        except Exception as e:
            # print(f"ERROR: Exception during query execution: {e}") # Removed print
            self.status.showMessage(f"Error: {e}", 5000)
            if "no such table" in str(e).lower() or "does not exist" in str(e).lower():
                QMessageBox.critical(
                    self,
                    "Table Error",
                    f"Table not found or invalid:\n\n{e}\n\nHint: For new SQLite connections, try 'SELECT * FROM example_table;'"
                )
            else:
                QMessageBox.critical(
                    self,
                    "Query Execution Error",
                    f"An error occurred while executing your SQL:\n\n{e}"
                )
        finally:
            if conn_obj:
                conn_obj.close()

    def load_joined_items(self, combo_box):
        """
        Populates the QComboBox with connection names and their data.
        The visible text shows hierarchy, and UserRole data holds connection details.
        """
        try:
            conn = sqlite.connect("hierarchy.db")
            cursor = conn.cursor()

            combo_box.clear()

            # Retrieve all items along with their category and subcategory names
            cursor.execute("""
            SELECT
                cat.name AS category_name,
                subcat.name AS subcategory_name,
                item.name AS item_name,
                item.connection_type, -- New: Retrieve connection type
                item.host,
                item.database,
                item.user,
                item.password,
                item.port,
                item.db_path,
                item.id
            FROM categories cat
            INNER JOIN subcategories subcat ON subcat.category_id = cat.id
            INNER JOIN items item ON item.subcategory_id = subcat.id
            ORDER BY category_name, subcategory_name, item_name;
            """)

            all_items = cursor.fetchall()

            for row in all_items:
                (category_name, subcategory_name, item_name, connection_type,
                 host, database, user, password, port, db_path, item_id) = row

                # Construct display text including category, subcategory, and type
                visible_text = f"[{connection_type}] {category_name} -> {subcategory_name} -> {item_name}"
                
                conn_data = {
                    "id": item_id,
                    "name": item_name,
                    "connection_type": connection_type,
                    "host": host,
                    "database": database,
                    "user": user,
                    "password": password,
                    "port": port,
                    "db_path": db_path
                }
                combo_box.addItem(visible_text)
                combo_box.setItemData(combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)

            conn.close()
            self.status.showMessage(f"Loaded {combo_box.count()} connection items into combo box.", 3000)

        except Exception as e:
            self.status.showMessage(f"Error loading joined items: {e}", 4000)
            # print(f"ERROR: Exception during load_joined_items: {e}") # Removed print

    def load_schema_for_selected_connection(self, index: QModelIndex):
        """
        Loads the schema of the selected connection into the schema tree view.
        This function is called when a connection item is clicked in the left-top tree.
        Crucially, it differentiates between SQLite, PostgreSQL, and Oracle.
        """
        # print(f"DEBUG: Entering load_schema_for_selected_connection for index: {index.row()}") # Removed print
        self.model_schema.clear()
        self.model_schema.setHorizontalHeaderLabels(['Name', 'Type'])

        item = self.model_connections.itemFromIndex(index)
        if self.get_item_depth(item) != 3: # Only load schema for connection items
            # print(f"DEBUG: Not a connection item, depth: {self.get_item_depth(item)}. Skipping schema load.") # Removed print
            return

        conn_data = item.data(Qt.ItemDataRole.UserRole)
        # print(f"DEBUG: Connection Data being used for schema load: {conn_data}") # Removed print

        conn_obj = None # Initialize to None
        cursor = None   # Initialize to None

        try:
            conn_type = conn_data.get("connection_type")
            if not conn_type:
                QMessageBox.warning(self, "Schema Load Error", "Connection type not defined for selected item.")
                return

            # --- CONNECTION TYPE DIFFERENTIATION LOGIC FOR SCHEMA LOAD ---
            if conn_type == "SQLite":
                # print(f"DEBUG: Identified as SQLite connection: {conn_data['db_path']}") # Removed print
                conn_obj = sqlite.connect(conn_data["db_path"])
                cursor = conn_obj.cursor()

                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
                tables = cursor.fetchall()
                # print(f"DEBUG: SQLite Tables fetched: {tables}") # Removed print
                for table_name_tuple in tables:
                    table_name = table_name_tuple[0]
                    table_item_name = QStandardItem(table_name)
                    table_item_name.setData("table", Qt.ItemDataRole.UserRole)
                    table_item_type = QStandardItem("TABLE")
                    self.model_schema.appendRow([table_item_name, table_item_type])

                    cursor.execute(f"PRAGMA table_info('{table_name}');")
                    columns = cursor.fetchall()
                    # print(f"DEBUG: SQLite Columns for table '{table_name}': {columns}") # Removed print
                    for col_info in columns:
                        col_name = col_info[1]
                        col_type = col_info[2]
                        column_item_name = QStandardItem(f"{col_name} ({col_type})")
                        column_item_name.setData("column", Qt.ItemDataRole.UserRole)
                        column_item_type = QStandardItem("COLUMN")
                        table_item_name.appendRow([column_item_name, column_item_type])
                        
            elif conn_type == "PostgreSQL":
                # print(f"DEBUG: Identified as PostgreSQL connection: {conn_data['host']}:{conn_data['port']}/{conn_data['database']}") # Removed print
                try:
                    conn_obj = psycopg2.connect(
                        host=conn_data["host"],
                        database=conn_data["database"],
                        user=conn_data["user"],
                        password=conn_data.get("password", ""),
                        port=int(conn_data["port"])
                    )
                    cursor = conn_obj.cursor()

                    cursor.execute("""
                        SELECT schema_name
                        FROM information_schema.schemata
                        WHERE schema_name NOT LIKE 'pg_%' AND schema_name != 'information_schema'
                        ORDER BY schema_name;
                    """)
                    schemas = cursor.fetchall()
                    # print(f"DEBUG: PostgreSQL Schemas fetched: {schemas}") # Removed print

                    for schema_name_tuple in schemas:
                        schema_name = schema_name_tuple[0]
                        schema_item_name = QStandardItem(schema_name)
                        schema_item_name.setData("schema", Qt.ItemDataRole.UserRole)
                        schema_item_type = QStandardItem("SCHEMA")
                        self.model_schema.appendRow([schema_item_name, schema_item_type])

                        cursor.execute(f"""
                            SELECT table_name, table_type
                            FROM information_schema.tables
                            WHERE table_schema = '{schema_name}'
                            AND table_type IN ('BASE TABLE', 'VIEW')
                            ORDER BY table_name;
                        """)
                        tables = cursor.fetchall()
                        # print(f"DEBUG: PostgreSQL Tables for schema '{schema_name}': {tables}") # Removed print

                        for table_name, table_type in tables:
                            table_item_name = QStandardItem(table_name)
                            display_type = "TABLE" if table_type == "BASE TABLE" else "VIEW"
                            table_item_name.setData(display_type.lower(), Qt.ItemDataRole.UserRole)
                            table_item_type = QStandardItem(display_type)
                            schema_item_name.appendRow([table_item_name, table_item_type])

                            cursor.execute(f"""
                                SELECT column_name, data_type
                                FROM information_schema.columns
                                WHERE table_schema = '{schema_name}' AND table_name = '{table_name}'
                                ORDER BY ordinal_position;
                            """)
                            columns = cursor.fetchall()
                            # print(f"DEBUG: PostgreSQL Columns for table '{table_name}': {columns}") # Removed print
                            for col_name, col_type in columns:
                                column_item_name = QStandardItem(f"{col_name} ({col_type})")
                                column_item_name.setData("column", Qt.ItemDataRole.UserRole)
                                column_item_type = QStandardItem("COLUMN")
                                table_item_name.appendRow([column_item_name, column_item_type])

                except psycopg2.OperationalError as op_err:
                    QMessageBox.critical(self, "Connection Error", f"Failed to connect to PostgreSQL:\n\n{op_err}")
                    self.status.showMessage(f"Connection error: {op_err}", 5000)
                    return
            elif conn_type == "Oracle":
                if oracledb is None:
                    QMessageBox.critical(self, "Oracle Driver Missing", "The 'oracledb' module is not installed. Cannot load schema.")
                    return
                # print(f"DEBUG: Identified as Oracle connection: {conn_data['host']}:{conn_data['port']}/{conn_data['database']}") # Removed print
                try:
                    dsn = f"{conn_data['host']}:{conn_data['port']}/{conn_data['database']}" # 'database' field is Service Name/SID
                    conn_obj = oracledb.connect(
                        user=conn_data["user"],
                        password=conn_data.get("password", ""),
                        dsn=dsn
                    )
                    cursor = conn_obj.cursor()

                    # Oracle Schemas (Users)
                    cursor.execute("""
                        SELECT username
                        FROM all_users
                        WHERE oracle_maintained = 'N'
                        ORDER BY username
                    """)
                    schemas = cursor.fetchall()
                    # print(f"DEBUG: Oracle Schemas (Users) fetched: {schemas}") # Removed print

                    for schema_name_tuple in schemas:
                        schema_name = schema_name_tuple[0]
                        schema_item_name = QStandardItem(schema_name)
                        schema_item_name.setData("schema", Qt.ItemDataRole.UserRole)
                        schema_item_type = QStandardItem("SCHEMA")
                        self.model_schema.appendRow([schema_item_name, schema_item_type])

                        # Oracle Tables/Views within the schema
                        cursor.execute(f"""
                            SELECT table_name, 'TABLE' AS object_type
                            FROM all_tables
                            WHERE owner = '{schema_name}'
                            UNION ALL
                            SELECT view_name, 'VIEW' AS object_type
                            FROM all_views
                            WHERE owner = '{schema_name}'
                            ORDER BY table_name
                        """)
                        tables_and_views = cursor.fetchall()
                        # print(f"DEBUG: Oracle Tables/Views for schema '{schema_name}': {tables_and_views}") # Removed print

                        for name, obj_type in tables_and_views:
                            table_item_name = QStandardItem(name)
                            table_item_name.setData(obj_type.lower(), Qt.ItemDataRole.UserRole)
                            table_item_type = QStandardItem(obj_type)
                            schema_item_name.appendRow([table_item_name, table_item_type])

                            # Oracle Columns for table/view
                            cursor.execute(f"""
                                SELECT column_name, data_type
                                FROM all_tab_columns
                                WHERE owner = '{schema_name}' AND table_name = '{name}'
                                ORDER BY column_id
                            """)
                            columns = cursor.fetchall()
                            # print(f"DEBUG: Oracle Columns for table/view '{name}': {columns}") # Removed print
                            for col_name, col_type in columns:
                                column_item_name = QStandardItem(f"{col_name} ({col_type})")
                                column_item_name.setData("column", Qt.ItemDataRole.UserRole)
                                column_item_type = QStandardItem("COLUMN")
                                table_item_name.appendRow([column_item_name, column_item_type])
                except oracledb.Error as ora_err:
                    QMessageBox.critical(self, "Connection Error", f"Failed to connect to Oracle:\n\n{ora_err}")
                    self.status.showMessage(f"Connection error: {ora_err}", 5000)
                    return
            else:
                self.status.showMessage("Cannot load schema: Unknown connection type.", 3000)
                # print(f"DEBUG: Failed to identify connection type for schema load. Conn_data: {conn_data}") # Removed print
                return

            self.status.showMessage(f"Schema loaded for '{item.text()}'", 3000)
            self.tree_schema.expandAll()
            self.tree_schema.resizeColumnToContents(0)
            self.tree_schema.resizeColumnToContents(1)

        except Exception as e:
            self.status.showMessage(f"Error loading schema: {e}", 5000)
            QMessageBox.critical(self, "Schema Load Error", f"Failed to load schema for '{item.text()}':\n\n{e}")
            # print(f"ERROR: Exception during load_schema_for_selected_connection: {e}") # Removed print
        finally:
            if conn_obj:
                conn_obj.close()

    def insert_schema_item_into_query_editor(self, index: QModelIndex):
        """
        Inserts the name of the double-clicked schema item (table or column)
        into the current query editor.
        """
        item = self.model_schema.itemFromIndex(index)
        if not item:
            return

        item_type = item.data(Qt.ItemDataRole.UserRole)
        item_text = item.text()

        if item_type == "column":
            match = re.match(r"(\w+)\s*\(.*\)", item_text)
            if match:
                item_name = match.group(1)
            else:
                item_name = item_text
        elif item_type in ["table", "view", "schema"]:
            item_name = item_text
        else:
            item_name = item_text

        current_tab = self.tab_widget.currentWidget()
        if current_tab:
            query_editor = current_tab.findChild(QTextEdit, "query_editor")
            if query_editor:
                current_cursor = query_editor.textCursor() 
                current_cursor.insertText(item_name)
                self.status.showMessage(f"Inserted '{item_name}' into query editor.", 2000)


if __name__ == "__main__":
    # init_db() # Ensure the database structure exists and clean up old data
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())