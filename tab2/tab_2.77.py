import sys
import time
import psycopg2
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QTextEdit, QComboBox, QTableView, QVBoxLayout,
    QWidget, QStatusBar, QToolBar, QSizePolicy, QPushButton,
    QInputDialog, QMessageBox, QMenu, QAbstractItemView, QLineEdit,
    QDialog, QFormLayout, QHBoxLayout, QFileDialog, QLabel, QStackedLayout
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QMovie
from PyQt6.QtCore import Qt, QModelIndex, QObject, pyqtSignal, QSize, QTimer, QRunnable, QThreadPool


# NEW CLASS: WorkerSignals
class WorkerSignals(QObject):
    finished = pyqtSignal(list, list)
    error = pyqtSignal(str)


# MODIFIED: QueryWorker now uses QRunnable
class QueryWorker(QRunnable):
    def __init__(self, conn_data, query, signals):
        super().__init__()
        self.conn_data = conn_data
        self.query = query
        self.signals = signals
        self.conn = None  # ডাটাবেস সংযোগ রাখার জন্য
        self._is_cancelled = False

    def run(self):
        try:
            if "path" in self.conn_data:
                self.conn = sqlite.connect(self.conn_data["path"])
            else:
                self.conn = psycopg2.connect(
                    host=self.conn_data["host"],
                    database=self.conn_data["database"],
                    user=self.conn_data["user"],
                    password=self.conn_data["password"],
                    port=int(self.conn_data["port"])
                )

            if self._is_cancelled:
                self.conn.close()
                self.signals.error.emit("Query cancelled by user.")
                return

            cursor = self.conn.cursor()
            cursor.execute(self.query)

            if self.query.lower().strip().startswith("select"):
                results = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                self.signals.finished.emit(results, columns)
            else:
                conn.commit()
                self.signals.finished.emit([], [])

            self.conn.close()

        except Exception as e:
            # বাতিল করার ফলে যে error হয়, তা এখানে ধরা হয়
            error_message = str(e)
            if "QueryCanceled" in error_message or "interrupted" in error_message:
                self.signals.error.emit("Query cancelled by user.")
            else:
                self.signals.error.emit(error_message)

    def cancel(self):
        """এই মেথডটি অন্য থ্রেড থেকে কল করা হবে"""
        self._is_cancelled = True
        if self.conn:
            try:
                # psycopg2 এবং sqlite3 উভয়ই থ্রেড-সেফ ক্যান্সেলেশন সমর্থন করে
                if isinstance(self.conn, psycopg2.extensions.connection):
                    self.conn.cancel()
                elif isinstance(self.conn, sqlite.Connection):
                    self.conn.interrupt()
            except Exception as e:
                print(f"Error during query cancellation: {e}")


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
        
        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self.test_connection)

        self.save_btn = QPushButton("Save")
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
            QMessageBox.warning(self, "Missing Info", "Connection name is required.")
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
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New SQLite Connection")

        self.name_input = QLineEdit()
        self.path_input = QLineEdit()

        form = QFormLayout()
        form.addRow("Connection Name:", self.name_input)
        form.addRow("Database Path:", self.path_input)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_file)
        form.addRow("", self.browse_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save_connection)

        self.create_btn = QPushButton("Create New")
        self.create_btn.clicked.connect(self.create_new_db)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.create_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select SQLite DB")
        if file_path:
            self.path_input.setText(file_path)

    def save_connection(self):
        if not self.name_input.text().strip() or not self.path_input.text().strip():
            QMessageBox.warning(self, "Missing Info", "Both fields are required.")
            return
        self.accept()

    def create_new_db(self):
       file_path, _ = QFileDialog.getSaveFileName(self, "Create SQLite DB", "", "SQLite Files (*.db)")
       if file_path:
          open(file_path, 'w').close()
          self.path_input.setText(file_path)
          QMessageBox.information(self, "Created", f"New DB created: {file_path}")

    def get_data(self):
        return {
            "name": self.name_input.text(),
            "path": self.path_input.text()
        }

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Splitter Layout with Tabs")
        self.setGeometry(100, 100, 1000, 750)
        
        self.query_start_time = 0
        self.query_timer = QTimer(self)
        self.query_timer.timeout.connect(self._update_query_status_time)

        self.threadpool = QThreadPool()
        self.current_worker = None # বর্তমানে চলমান ওয়ার্কার ট্র্যাক করার জন্য
        print(f"Multithreading with maximum {self.threadpool.maxThreadCount()} threads")

        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.permanent_status_label = QLabel()
        self.status.addPermanentWidget(self.permanent_status_label)
        self.active_schema_conn_details = None

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeView()
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.clicked.connect(self.item_clicked)
        self.tree.doubleClicked.connect(self.item_double_clicked)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        left_layout.addWidget(self.tree)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['Name'])
        self.tree.setModel(self.model)
        self.load_data()

        vertical_splitter_left = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter_left.addWidget(self.tree)

        self.db_tree_view = QTreeView()
        self.db_tree_model = QStandardItemModel()
        self.db_tree_model.setHorizontalHeaderLabels(["Schema/Tables"]) 
        self.db_tree_view.setModel(self.db_tree_model)
        self.db_tree_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.db_tree_view.customContextMenuRequested.connect(self.show_db_tree_context_menu)
        vertical_splitter_left.addWidget(self.db_tree_view)

        left_layout.addWidget(vertical_splitter_left)
        vertical_splitter_left.setSizes([240, 360])
        main_splitter.addWidget(left_panel)

        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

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
        # নতুন Cancel অ্যাকশন তৈরি করা
        self.cancel_action = QAction(QIcon("assets/cancel_icon.png"), "Cancel", self)
        self.cancel_action.triggered.connect(self.cancel_query)
        self.cancel_action.setEnabled(False) # ডিফল্টভাবে নিষ্ক্রিয়

    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)
        actions_menu.addAction(self.cancel_action) # মেনুতে Cancel অ্যাকশন যোগ করা
        about_menu = menubar.addMenu("&About")

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        left_spacer = QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(left_spacer)
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        toolbar.addAction(self.cancel_action) # টুলবারে Cancel অ্যাকশন যোগ করা
        toolbar.addWidget(right_spacer)
        self.addToolBar(toolbar)

    def add_tab(self):
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        db_combo_box = QComboBox()
        db_combo_box.setObjectName("db_combo_box")
        db_combo_box.activated.connect(self.clear_query_and_results)
        layout.addWidget(db_combo_box)
        self.load_joined_items(db_combo_box)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        vertical_splitter.addWidget(text_edit)

        results_container = QWidget()
        results_container.setObjectName("results_container")
        results_layout = QStackedLayout(results_container)
        results_layout.setContentsMargins(0, 0, 0, 0)

        table_view = QTableView()
        table_view.setObjectName("result_table")
        
        stylesheet = """
            QTableView {
                background-color: #FFFFFF;
                alternate-background-color: #F0F0F0;
                gridline-color: #DCDCDC;
                border: 1px solid #DCDCDC;
                color: #000000;
                selection-background-color: #A0C4FF;
                selection-color: #000000;
            }
            QTableView::item {
                padding: 5px;
            }
            QHeaderView::section {
                background-color: #464646;
                color: #FFFFFF;
                padding: 4px;
                border: 1px solid #DCDCDC;
                font-weight: bold;
            }
            QTableView::corner-button {
                background-color: #464646;
            }
            
        """
        table_view.setStyleSheet(stylesheet)
        table_view.setAlternatingRowColors(True)

        results_layout.addWidget(table_view)

        loading_overlay = QWidget()
        page_layout = QVBoxLayout(loading_overlay)
        center_content_widget = QWidget()
        content_layout = QHBoxLayout(center_content_widget)
        spinner_label = QLabel()
        spinner_movie = QMovie("assets/spinner.gif")
        spinner_movie.setScaledSize(QSize(60, 60))
        spinner_label.setMovie(spinner_movie)
        spinner_label.setObjectName("spinner_label")
        message_label = QLabel("Waiting for the query to complete...")
        message_label.setObjectName("message_label")
        content_layout.addWidget(spinner_label)
        content_layout.addWidget(message_label)
        page_layout.addStretch()
        page_layout.addWidget(center_content_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        page_layout.addStretch()
        results_layout.addWidget(loading_overlay)

        vertical_splitter.addWidget(results_container)
        vertical_splitter.setSizes([300, 300])
        layout.addWidget(vertical_splitter)

        # START: বাম-অ্যালাইনড স্ট্যাটাস বার
        status_bar_layout = QHBoxLayout()
        status_label = QLabel("Ready")
        status_label.setObjectName("status_label")
        
        status_bar_layout.addWidget(status_label)
        status_bar_layout.addStretch() # সবকিছু বাম দিকে ঠেলে দেয়
        
        layout.addLayout(status_bar_layout)
        # END: বাম-অ্যালাইনড স্ট্যাটাস বার
        
        tab_content.setLayout(layout)
        index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.count() + 1}")
        self.tab_widget.setCurrentIndex(index)
        self.renumber_tabs()

    def clear_query_and_results(self):
        current_tab = self.tab_widget.currentWidget()
        if current_tab:
            query_editor = current_tab.findChild(QTextEdit, "query_editor")
            if query_editor:
                query_editor.clear()

            table_view = current_tab.findChild(QTableView, "result_table")
            if table_view:
                table_view.setModel(None)
            
            status_label = current_tab.findChild(QLabel, "status_label")
            if status_label:
                status_label.setText("Ready")

            self.status.showMessage("Ready for new query.", 3000)

    def close_tab(self, index):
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
        conn = sqlite.connect('hierarchy5.db')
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
            self.model.appendRow(cat_item)
        conn.close()
    
    def item_clicked(self, index):
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)
        if depth == 3:
            self.update_schema_view(item)
            
    def update_schema_view(self, item):
        item_id = item.data(Qt.ItemDataRole.UserRole)
        conn_db = sqlite.connect('hierarchy5.db')
        c = conn_db.cursor()
        c.execute("SELECT host, \"database\", \"user\", password, port, path FROM items WHERE id=?", (item_id,))
        item_data = c.fetchone()
        conn_db.close()

        if not item_data:
            self.status.showMessage("Connection details not found.", 3000)
            return

        host, db, user, pwd, port, path = item_data
        
        self.active_schema_conn_details = None

        if path: 
            conn_details = {"path": path}
            self.load_sqlite_schema(conn_details)
            self.active_schema_conn_details = conn_details
        elif host: 
            conn_details = {"host": host, "database": db, "user": user, "password": pwd, "port": port}
            self.load_pg_schema(conn_details)
            self.active_schema_conn_details = conn_details

    def load_pg_schema(self, conn_data):
        self.db_tree_model.clear()
        self.db_tree_model.setHorizontalHeaderLabels(["Name", "Type"])
        try:
            conn = psycopg2.connect(
                host=conn_data["host"],
                database=conn_data["database"],
                user=conn_data["user"],
                password=conn_data["password"],
                port=int(conn_data["port"])
            )
            cursor = conn.cursor()
            cursor.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name NOT IN ('information_schema', 'pg_catalog') ORDER BY schema_name;")
            schemas = cursor.fetchall()
            for (schema_name,) in schemas:
                schema_item = QStandardItem(schema_name)
                schema_type_item = QStandardItem("Schema")
                schema_item.setEditable(False)
                schema_type_item.setEditable(False)
                cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s AND table_type = 'BASE TABLE' ORDER BY table_name;", (schema_name,))
                tables = cursor.fetchall()
                for (table_name,) in tables:
                    table_item = QStandardItem(table_name)
                    table_type = QStandardItem("Table")
                    table_item.setEditable(False)
                    table_type.setEditable(False)
                    schema_item.appendRow([table_item, table_type])
                self.db_tree_model.appendRow([schema_item, schema_type_item])
            cursor.close()
            conn.close()
            self.status.showMessage(f"Loaded schema for {conn_data['database']}", 3000)
        except Exception as e:
            self.db_tree_model.clear()
            self.db_tree_model.setHorizontalHeaderLabels(["Error"])
            self.db_tree_model.appendRow(QStandardItem("Failed to load schema"))
            self.status.showMessage(f"Error loading DB schema: {e}", 5000)
            print("Error loading DB schema:", e)
            
    def load_sqlite_schema(self, conn_data):
        self.db_tree_model.clear()
        self.db_tree_model.setHorizontalHeaderLabels(["Name", "Type"])
        try:
            conn = sqlite.connect(conn_data["path"])
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
            tables = cursor.fetchall()
            # In SQLite, tables don't have a user-defined schema parent like in PG,
            # so we create a generic parent item for them for UI consistency.
            tables_root_item = QStandardItem("main")
            tables_root_item.setEditable(False)
            type_item = QStandardItem("Schema") # Treat it like a schema group
            type_item.setEditable(False)
            
            if not tables:
                no_tables_item = QStandardItem("No tables found")
                no_tables_item.setEditable(False)
                tables_root_item.appendRow(no_tables_item)

            for (table_name,) in tables:
                table_item = QStandardItem(table_name)
                table_type = QStandardItem("Table")
                table_item.setEditable(False)
                table_type.setEditable(False)
                tables_root_item.appendRow([table_item, table_type])

            self.db_tree_model.appendRow([tables_root_item, type_item])
            conn.close()
            self.status.showMessage(f"Loaded tables from {conn_data['path']}", 3000)
        except Exception as e:
            self.db_tree_model.clear()
            self.db_tree_model.setHorizontalHeaderLabels(["Error"])
            self.db_tree_model.appendRow(QStandardItem("Failed to load schema"))
            self.status.showMessage(f"Error loading SQLite schema: {e}", 5000)
            print("Error loading SQLite schema:", e)

    def item_double_clicked(self, index: QModelIndex):
        item = self.model.itemFromIndex(index)
        if self.get_item_depth(item) == 3:
            print(f"Double-clicked on: {item.text()}")

    def get_item_depth(self, item):
        depth = 0
        while item is not None:
            item = item.parent()
            depth += 1
        return depth

    def show_context_menu(self, pos):
        index = self.tree.indexAt(pos)
        if not index.isValid(): return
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
            subcat_name = item.text().lower()
            if "postgresql" in subcat_name or "aiven" in subcat_name or "localhost" in subcat_name:
                add_pg_conn = QAction("New PostgreSQL Connection", self)
                add_pg_conn.triggered.connect(lambda: self.add_postgres_connection(item))
                menu.addAction(add_pg_conn)
            elif "sqlite" in subcat_name or "dev" in subcat_name or "database" in subcat_name:
                add_sqlite_conn = QAction("New SQLite Connection", self)
                add_sqlite_conn.triggered.connect(lambda: self.add_sqlite_connection(item))
                menu.addAction(add_sqlite_conn)
            menu.addSeparator()
            edit_action = QAction("Edit Group", self)
            edit_action.triggered.connect(lambda: self.edit_subcategory(item))
            menu.addAction(edit_action)
            delete_action = QAction("Delete Group", self)
            delete_action.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete_action)
        elif depth == 3:
            edit_item_action = QAction("Edit Connection", self)
            edit_item_action.triggered.connect(lambda: self.edit_item(item))
            menu.addAction(edit_item_action)
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def show_db_tree_context_menu(self, pos):
        index = self.db_tree_view.indexAt(pos)
        if not index.isValid():
            return

        type_index = index.sibling(index.row(), 1)
        type_item = self.db_tree_model.itemFromIndex(type_index)

        if type_item and type_item.text().lower() == 'table':
            menu = QMenu()
            
            view_menu = QMenu("View/Edit Data", self)
            
            view_all_action = QAction("All Rows", self)
            view_all_action.triggered.connect(lambda: self.query_all_from_table(index))
            view_menu.addAction(view_all_action)
            
            menu.addMenu(view_menu)
            menu.exec(self.db_tree_view.viewport().mapToGlobal(pos))

    def query_all_from_table(self, index):
        # প্রথমে সক্রিয় স্কিমার কানেকশন বিবরণ আছে কিনা তা পরীক্ষা করুন
        if not self.active_schema_conn_details:
            QMessageBox.warning(self, "No Connection", "Active schema connection details not found.")
            return

        # একটি নতুন ট্যাব তৈরি করুন এবং এটিকে সক্রিয় করুন
        self.add_tab()
        new_tab = self.tab_widget.currentWidget()

        # টেবিল এবং স্কিমার তথ্য পান
        table_item = self.db_tree_model.itemFromIndex(index.sibling(index.row(), 0))
        if not table_item:
            # যদি টেবিল আইটেম না পাওয়া যায়, তাহলে নতুন তৈরি ট্যাবটি বন্ধ করে দিন
            self.tab_widget.removeTab(self.tab_widget.currentIndex())
            self.renumber_tabs()
            return
        table_name = table_item.text()

        # ডাটাবেজের ধরনের উপর ভিত্তি করে কোয়েরি তৈরি করুন
        query = ""
        is_sqlite = "path" in self.active_schema_conn_details

        if is_sqlite:
            # SQLite এর জন্য কোয়েরি
            query = f'SELECT * FROM "{table_name}";'
        else:  # PostgreSQL এর জন্য
            parent_index = index.parent()
            if not parent_index.isValid():
                QMessageBox.warning(self, "Error", "Could not determine schema for the selected table.")
                self.tab_widget.removeTab(self.tab_widget.currentIndex())
                self.renumber_tabs()
                return
            schema_item = self.db_tree_model.itemFromIndex(parent_index)
            schema_name = schema_item.text()
            # PostgreSQL এর জন্য কোয়েরি (স্কিমার নাম সহ)
            query = f'SELECT * FROM "{schema_name}"."{table_name}";'

        # নতুন ট্যাবের UI উপাদানগুলো খুঁজুন
        query_editor = new_tab.findChild(QTextEdit, "query_editor")
        combo_box = new_tab.findChild(QComboBox, "db_combo_box")

        if not query_editor or not combo_box:
            QMessageBox.critical(self, "UI Error", "Could not find components in the new tab.")
            return
        
        # কোয়েরি এডিটরে কোয়েরিটি লিখুন
        query_editor.setPlainText(query)

        # ড্রপডাউনে সঠিক কানেকশন খুঁজুন এবং সেট করুন
        found_connection = False
        for i in range(combo_box.count()):
            item_data = combo_box.itemData(i, Qt.ItemDataRole.UserRole)
            
            # তুলনার জন্য ডেটা স্বাভাবিক করুন (port int বা str হতে পারে)
            normalized_item_data = item_data.copy()
            if 'port' in normalized_item_data and normalized_item_data.get('port') is not None:
                normalized_item_data['port'] = str(normalized_item_data['port'])

            normalized_active_details = self.active_schema_conn_details.copy()
            if 'port' in normalized_active_details and normalized_active_details.get('port') is not None:
                 normalized_active_details['port'] = str(normalized_active_details['port'])

            if normalized_item_data == normalized_active_details:
                combo_box.setCurrentIndex(i)
                found_connection = True
                break
        
        # যদি কানেকশন পাওয়া যায় তবে কোয়েরিটি চালান
        if found_connection:
            self.execute_query()
        else:
            QMessageBox.warning(self, "Connection Not Found",
                                "The connection for the selected table could not be found "
                                "in the new tab's dropdown. The query has been populated, "
                                "but you must select the correct connection manually and execute.")

    def edit_subcategory(self, item):
        subcat_id = item.data(Qt.ItemDataRole.UserRole)
        current_name = item.text()
        new_name, ok = QInputDialog.getText(self, "Edit Group", "Enter new group name:", QLineEdit.EchoMode.Normal, current_name)
        if ok and new_name and new_name.strip() != current_name:
            try:
                conn = sqlite.connect('hierarchy5.db')
                c = conn.cursor()
                c.execute("UPDATE subcategories SET name = ? WHERE id = ?", (new_name.strip(), subcat_id))
                conn.commit()
                conn.close()
                self.load_data()
                self.status.showMessage(f"Group '{current_name}' updated to '{new_name}'.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to update group:\n{e}")

    def edit_item(self, item):
        item_id = item.data(Qt.ItemDataRole.UserRole)
        try:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            c.execute("SELECT name, subcategory_id, host, \"database\", \"user\", password, port, path FROM items WHERE id=?", (item_id,))
            item_data = c.fetchone()
            conn.close()
            if not item_data:
                QMessageBox.warning(self, "Not Found", "Connection details not found.")
                return
            name, subcat_id, host, db, user, pwd, port, path = item_data
            if path:
                dialog = SQLiteConnectionDialog(self)
                dialog.setWindowTitle("Edit SQLite Connection")
                dialog.save_btn.setText("Update")
                dialog.name_input.setText(name)
                dialog.path_input.setText(path)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    new_data = dialog.get_data()
                    conn = sqlite.connect('hierarchy5.db')
                    c = conn.cursor()
                    c.execute("UPDATE items SET name=?, path=? WHERE id=?", (new_data['name'], new_data['path'], item_id))
                    conn.commit()
                    conn.close()
                    self.load_data()
                    self.load_joined_items_for_all_tabs()
                    self.status.showMessage("SQLite connection updated.", 3000)
            elif host:
                dialog = PostgresConnectionDialog(self)
                dialog.setWindowTitle("Edit PostgreSQL Connection")
                dialog.save_btn.setText("Update")
                dialog.name_input.setText(name)
                dialog.host_input.setText(host)
                dialog.port_input.setText(str(port) if port else "")
                dialog.db_input.setText(db)
                dialog.user_input.setText(user)
                dialog.password_input.setText(pwd)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    new_data = dialog.get_data()
                    conn = sqlite.connect('hierarchy5.db')
                    c = conn.cursor()
                    c.execute("UPDATE items SET name=?, host=?, \"database\"=?, \"user\"=?, password=?, port=? WHERE id=?",
                              (new_data['name'], new_data['host'], new_data['database'], new_data['user'], new_data['password'], new_data['port'], item_id))
                    conn.commit()
                    conn.close()
                    self.load_data()
                    self.load_joined_items_for_all_tabs()
                    self.status.showMessage("PostgreSQL connection updated.", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to edit connection:\n{e}")

    def load_joined_items_for_all_tabs(self):
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            combo_box = tab.findChild(QComboBox, "db_combo_box")
            if combo_box:
                current_text = combo_box.currentText()
                self.load_joined_items(combo_box)
                index = combo_box.findText(current_text)
                if index != -1:
                    combo_box.setCurrentIndex(index)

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
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)", (name, parent_item.data(Qt.ItemDataRole.UserRole)))
            conn.commit()
            conn.close()
            self.load_data()

    def add_postgres_connection(self, parent_item):
        dialog = PostgresConnectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            subcat_id = parent_item.data(Qt.ItemDataRole.UserRole)
            try:
                conn = sqlite.connect("hierarchy5.db")
                c = conn.cursor()
                c.execute("INSERT INTO items (name, subcategory_id, host, \"database\", \"user\", password, port) VALUES (?, ?, ?, ?, ?, ?, ?)",
                          (data["name"], subcat_id, data["host"], data["database"], data["user"], data["password"], data["port"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.load_joined_items_for_all_tabs()
                self.status.showMessage("PostgreSQL connection saved.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save PostgreSQL connection:\n{e}")

    def add_sqlite_connection(self, parent_item):
        dialog = SQLiteConnectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            subcat_id = parent_item.data(Qt.ItemDataRole.UserRole)
            try:
                conn = sqlite.connect("hierarchy5.db")
                c = conn.cursor()
                c.execute("INSERT INTO items (name, subcategory_id, path) VALUES (?, ?, ?)", (data["name"], subcat_id, data["path"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.load_joined_items_for_all_tabs()
                self.status.showMessage("SQLite connection saved.", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save SQLite connection:\n{e}")

    def delete_category(self, item):
        reply = QMessageBox.question(self, "Delete Category", "This will delete all Groups and Connections! Continue?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            cat_id = item.data(Qt.ItemDataRole.UserRole)
            c.execute("DELETE FROM subcategories WHERE category_id=?", (cat_id,))
            c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
            conn.commit()
            conn.close()
            self.load_data()
            self.load_joined_items_for_all_tabs()

    def delete_subcategory(self, item):
        reply = QMessageBox.question(self, "Delete Group", "This will delete all Connections! Continue?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole)
            c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
            c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))
            conn.commit()
            conn.close()
            self.load_data()
            self.load_joined_items_for_all_tabs()

    def delete_item(self, item):
        conn = sqlite.connect('hierarchy5.db')
        c = conn.cursor()
        item_id = item.data(Qt.ItemDataRole.UserRole)
        c.execute("DELETE FROM items WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self.load_data()
        self.load_joined_items_for_all_tabs()

    def _update_query_status_time(self):
        if self.query_start_time:
            elapsed_time = time.time() - self.query_start_time
            current_tab = self.tab_widget.currentWidget()
            if current_tab:
                status_label = current_tab.findChild(QLabel, "status_label")
                if status_label:
                    status_label.setText(f"Waiting for the query to complete... ({elapsed_time:.1f}s)")
        else:
            self.query_timer.stop()
            
    def _reset_query_ui_state(self):
        """কোয়েরি শেষ হলে বা বাতিল হলে UI রিসেট করে"""
        self.query_timer.stop()
        self.query_start_time = 0
        self.current_worker = None
        self.execute_action.setEnabled(True)
        self.cancel_action.setEnabled(False)
        
        current_tab = self.tab_widget.currentWidget()
        if not current_tab: return
        
        results_container = current_tab.findChild(QWidget, "results_container")
        if results_container:
            stacked_layout = results_container.layout()
            spinner_label = results_container.findChild(QLabel, "spinner_label")
            if spinner_label and spinner_label.movie():
                spinner_label.movie().stop()
            if stacked_layout:
                stacked_layout.setCurrentIndex(0) # ফলাফল টেবিল দেখায়

    def execute_query(self):
        if self.current_worker:
            QMessageBox.information(self, "Busy", "A query is already running.")
            return

        current_tab = self.tab_widget.currentWidget()
        if not current_tab: return

        query_editor = current_tab.findChild(QTextEdit, "query_editor")
        db_combo_box = current_tab.findChild(QComboBox, "db_combo_box")
        query = query_editor.toPlainText().strip()

        if db_combo_box.currentIndex() == -1 or not query:
            self.status.showMessage("Please select a database and write a query.", 3000)
            return

        conn_data = db_combo_box.currentData(Qt.ItemDataRole.UserRole)
        if not conn_data:
            QMessageBox.warning(self, "Connection Error", "Could not find connection data.")
            return

        results_container = current_tab.findChild(QWidget, "results_container")
        stacked_layout = results_container.layout()
        spinner_label = results_container.findChild(QLabel, "spinner_label")
        status_label = current_tab.findChild(QLabel, "status_label")

        if not all([results_container, stacked_layout, spinner_label, status_label]):
            QMessageBox.critical(self, "UI Error", "Could not find loading UI components.")
            return
        
        # UI স্টেট আপডেট: কোয়েরি শুরু
        self.execute_action.setEnabled(False)
        self.cancel_action.setEnabled(True)
        self.query_start_time = time.time()
        self.query_timer.start(100)
        status_label.setText("Waiting for the query to complete...")

        spinner_label.movie().start()
        stacked_layout.setCurrentIndex(1) # লোডিং স্পিনার দেখায়
        self.permanent_status_label.setText("Waiting for the query to complete...")

        signals = WorkerSignals()
        worker = QueryWorker(conn_data, query, signals)
        self.current_worker = worker # বর্তমান ওয়ার্কার রেফারেন্স সংরক্ষণ

        signals.finished.connect(self.on_query_success)
        signals.error.connect(self.on_query_error)
        self.threadpool.start(worker)

    def cancel_query(self):
        """Cancel বাটনে ক্লিক করলে এই মেথডটি কল হবে"""
        if self.current_worker:
            status_label = self.tab_widget.currentWidget().findChild(QLabel, "status_label")
            if status_label:
                status_label.setText("Cancelling query...")
            self.current_worker.cancel()
            self._reset_query_ui_state() # UI রিসেট করে দেওয়া

    def on_query_success(self, results, columns):
        elapsed_time = time.time() - self.query_start_time
        self._reset_query_ui_state()

        current_tab = self.tab_widget.currentWidget()
        if not current_tab: return

        table_view = current_tab.findChild(QTableView, "result_table")
        status_label = current_tab.findChild(QLabel, "status_label")
        
        num_rows = len(results)
        if columns:
            model = QStandardItemModel()
            model.setHorizontalHeaderLabels(columns)
            for row in results:
                model.appendRow([QStandardItem(str(cell)) for cell in row])
            table_view.setModel(model)
            success_message = f"Query executed successfully. {num_rows} rows returned."
        else:
            table_view.setModel(None)
            success_message = "Query executed successfully."

        if status_label:
            status_label.setText(f"Query executed successfully | Total rows: {num_rows} | Time for executing: {elapsed_time:.3f}s")
        
        self.permanent_status_label.setText(success_message)
        QTimer.singleShot(5000, lambda: self.permanent_status_label.clear())

    def on_query_error(self, error_message):
        elapsed_time = time.time() - self.query_start_time
        self._reset_query_ui_state()
        
        current_tab = self.tab_widget.currentWidget()
        if not current_tab: return
        
        status_label = current_tab.findChild(QLabel, "status_label")

        if "cancelled by user" in error_message.lower():
            if status_label:
                status_label.setText(f"Query cancelled by user. | Execution time: {elapsed_time:.3f}s")
            self.permanent_status_label.setText("Query Cancelled.")
            QTimer.singleShot(5000, lambda: self.permanent_status_label.clear())
        else:
            if status_label:
                status_label.setText(f"Query failed to execute. | Execution time: {elapsed_time:.3f}s")
            self.permanent_status_label.setText("Error occurred.")
            QTimer.singleShot(5000, lambda: self.permanent_status_label.clear())
            QMessageBox.critical(self, "Query Execution Error", f"An error occurred:\n\n{error_message}")


    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy5.db")
            cursor = conn.cursor()
            combo_box.clear()
            
            cursor.execute("SELECT c.name, sc.name, i.name, i.host, i.database, i.user, i.password, i.port FROM items i JOIN subcategories sc ON i.subcategory_id = sc.id JOIN categories c ON sc.category_id = c.id WHERE i.path IS NULL OR i.path = ''")
            pg_rows = cursor.fetchall()
            for row in pg_rows:
                visible_text = f"{row[0]} -> {row[1]} -> {row[2]}"
                conn_data = {"host": row[3], "database": row[4], "user": row[5], "password": row[6], "port": row[7]}
                combo_box.addItem(visible_text, conn_data)
            
            cursor.execute("SELECT c.name, sc.name, i.name, i.path FROM items i JOIN subcategories sc ON i.subcategory_id = sc.id JOIN categories c ON sc.category_id = c.id WHERE i.path IS NOT NULL AND i.path != ''")
            sqlite_rows = cursor.fetchall()
            for row in sqlite_rows:
                visible_text = f"{row[0]} -> {row[1]} -> {row[2]}"
                conn_data = {"path": row[3]}
                combo_box.addItem(visible_text, conn_data)
          
            conn.close()
            
            default_text = "PostgreSQL 16 -> aiven.io -> test_database"
            index = combo_box.findText(default_text, Qt.MatchFlag.MatchFixedString)
            if index >= 0:
                combo_box.setCurrentIndex(index)
                
            self.status.showMessage(f"Loaded {len(pg_rows) + len(sqlite_rows)} connections.", 3000)

        except Exception as e:
            self.status.showMessage(f"Error loading connections: {e}", 4000)
            print(f"Error loading connections: {e}")
    
    

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())