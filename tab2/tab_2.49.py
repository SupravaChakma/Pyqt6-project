import sys
import psycopg2
import sqlite3 as sqlite
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTreeView, QTabWidget,
    QSplitter, QTextEdit, QComboBox, QTableView, QVBoxLayout,
    QWidget, QStatusBar, QToolBar, QSizePolicy, QPushButton,
    QInputDialog, QMessageBox, QMenu, QAbstractItemView,QLineEdit,
    QDialog,QFormLayout,QHBoxLayout,QFileDialog
)
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem, QFileSystemModel
from PyQt6.QtCore import Qt, QModelIndex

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
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New SQLite Connection")

        # Input fields
        self.name_input = QLineEdit()
        self.path_input = QLineEdit()

        # Layout for form fields
        form = QFormLayout()
        form.addRow("Connection Name:", self.name_input)
        form.addRow("Database Path:", self.path_input)

        # Browse button
        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_file)
        form.addRow("", self.browse_btn)

        # Buttons
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save_connection)

        self.create_btn = QPushButton("Create New")
        self.create_btn.clicked.connect(self.create_new_db)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_connection)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.create_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)


        # Main layout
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
            QMessageBox.warning(self, "Missing Info",
                                "Both fields are required.")
            return
        self.accept()

    
    def create_new_db(self):
       file_path, _ = QFileDialog.getSaveFileName(self, "Create SQLite DB", "", "SQLite Files (*.db)")
       if file_path:
          open(file_path, 'w').close()  # create empty file
          self.path_input.setText(file_path)
          QMessageBox.information(self, "Created", f"New DB created: {file_path}")

    def cancel_connection(self):
        self.reject()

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
        
        self.db_tree_view = QTreeView()
        self.db_tree_model = QStandardItemModel()
        self.db_tree_model.setHorizontalHeaderLabels(["PostgreSQL Schema & Tables"])
        self.db_tree_view.setModel(self.db_tree_model)
        vertical_splitter.addWidget(self.db_tree_view)

# Load the schema and tables from PostgreSQL
        self.load_pg_schema_tables()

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
        # toolbar.addAction(self.execute1_action)
        # toolbar.addAction(self.execute2_action)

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

        #  text_edit
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        path = "hierarchy5.db"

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

        conn = sqlite.connect('hierarchy5.db')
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

    def item_clicked(self, index):
        item = self.model.itemFromIndex(index)
        depth = self.get_item_depth(item)

        if depth == 3:
            selected_name = item.text()
            current_tab = self.tab_widget.currentWidget()
            if current_tab:
                combo_box = current_tab.findChild(QComboBox, "db_combo_box")
                if combo_box:
                    if combo_box.findText(selected_name) == -1:
                        combo_box.addItem(selected_name)
                    combo_box.setCurrentText(selected_name)
                    self.status.showMessage(
                        f" Selected: {selected_name}", 3000)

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

        if depth == 1:  # Category
            add_subcat = QAction("Add Group", self)
            add_subcat.triggered.connect(lambda: self.add_subcategory(item))
            menu.addAction(add_subcat)

            delete = QAction("Delete Category", self)
            delete.triggered.connect(lambda: self.delete_category(item))
            menu.addAction(delete)

        elif depth == 2:  # Subcategory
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

            # --- নতুন অপশন যোগ করা হয়েছে ---
            edit_action = QAction("Edit Group", self)
            edit_action.triggered.connect(lambda: self.edit_subcategory(item))
            menu.addAction(edit_action)
            
            delete_action = QAction("Delete Group", self)
            delete_action.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete_action)
            # --- শেষ ---

        elif depth == 3:  # Item
            # --- নতুন অপশন যোগ করা হয়েছে ---
            edit_item_action = QAction("Edit Connection", self)
            edit_item_action.triggered.connect(lambda: self.edit_item(item))
            menu.addAction(edit_item_action)
            # --- শেষ ---

            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

    # --- নতুন মেথড ---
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

    # --- নতুন মেথড ---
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

            # แยก করা ডেটা
            name, subcat_id, host, db, user, pwd, port, path = item_data
            
            # SQLite কানেকশন এডিট
            if path:
                dialog = SQLiteConnectionDialog(self)
                dialog.setWindowTitle("Edit SQLite Connection")
                dialog.save_btn.setText("Update")
                
                # আগের ডেটা দিয়ে ডায়ালগ পূরণ করা
                dialog.name_input.setText(name)
                dialog.path_input.setText(path)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    new_data = dialog.get_data()
                    conn = sqlite.connect('hierarchy5.db')
                    c = conn.cursor()
                    c.execute("UPDATE items SET name=?, path=? WHERE id=?",
                              (new_data['name'], new_data['path'], item_id))
                    conn.commit()
                    conn.close()
                    self.load_data()
                    self.load_joined_items_for_all_tabs()
                    self.status.showMessage("SQLite connection updated.", 3000)

            # PostgreSQL কানেকশন এডিট
            elif host:
                dialog = PostgresConnectionDialog(self)
                dialog.setWindowTitle("Edit PostgreSQL Connection")
                dialog.save_btn.setText("Update")

                # আগের ডেটা দিয়ে ডায়ালগ পূরণ করা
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
                    c.execute("""UPDATE items SET name=?, host=?, "database"=?, "user"=?, password=?, port=? 
                                 WHERE id=?""",
                              (new_data['name'], new_data['host'], new_data['database'],
                               new_data['user'], new_data['password'], new_data['port'], item_id))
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
                self.load_joined_items(combo_box)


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
            c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)",
                      (name, parent_item.data(Qt.ItemDataRole.UserRole)))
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
                c.execute("""
                INSERT INTO items (name, subcategory_id, host, "database", "user", password, port)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (data["name"], subcat_id, data["host"], data["database"], data["user"], data["password"], data["port"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.status.showMessage("PostgreSQL connection saved.", 3000)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Failed to save PostgreSQL connection:\n{e}")

    def add_sqlite_connection(self, parent_item):
        dialog = SQLiteConnectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            subcat_id = parent_item.data(Qt.ItemDataRole.UserRole)
            try:
                conn = sqlite.connect("hierarchy5.db")
                c = conn.cursor()
                c.execute("""
                INSERT INTO items (name, subcategory_id, path)
                VALUES (?, ?, ?)
                """, (data["name"], subcat_id, data["path"]))
                conn.commit()
                conn.close()
                self.load_data()
                self.status.showMessage("SQLite connection saved.", 3000)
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
            conn = sqlite.connect('hierarchy5.db')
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
            conn = sqlite.connect('hierarchy5.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole)

            c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
            c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))

            conn.commit()
            conn.close()
            self.load_data()
    
    def delete_item(self, item):
        conn = sqlite.connect('hierarchy5.db')
        c = conn.cursor()
        item_id = item.data(Qt.ItemDataRole.UserRole)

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
            if "path" in conn_data:
                conn = sqlite.connect(conn_data["path"])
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

    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy5.db")
            cursor = conn.cursor()

            cursor.execute("""
            SELECT 
                c.name, sc.name, i.name,
                i.host,i.database,i.user, i.password,i.port,i.path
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
            cursor.execute("SELECT name, path FROM items")

            sqlite_rows = cursor.fetchall()
            for name, path in sqlite_rows:
                visible_text = f"SQLite -> {name} -> {path}"
                conn_data = {"path": "hierarchy5.db"}
                combo_box.addItem(visible_text)
                combo_box.setItemData(
                    combo_box.count() - 1, conn_data, Qt.ItemDataRole.UserRole)
            conn.close()
            self.status.showMessage(f"Loaded {len(rows)} items", 3000)

        except Exception as e:
            self.status.showMessage(f"Error loading joined items: {e}", 4000)
    
    def load_pg_schema_tables(self):
      host = "pg-arcng-surajchakma-arc.a.aivencloud.com"
      database = "test_database"
      try:
          conn = psycopg2.connect(
              host=host,
              database=database,
              user="dbc",
              password="dbc",
              port=16884
          )
          cursor = conn.cursor()

          self.db_tree_model.clear()
          self.db_tree_model.setHorizontalHeaderLabels(["Name", "Type"])

        # Create top-level "public" schema item
          public_item = QStandardItem("public")
          public_type = QStandardItem("Schema")
          public_item.setEditable(False)
          public_type.setEditable(False)

        # Get all user-defined schemas (excluding system and public)
          cursor.execute("""
              SELECT schema_name
              FROM information_schema.schemata
              WHERE schema_name NOT IN ('information_schema', 'pg_catalog', 'public')
              ORDER BY schema_name;
          """)
          schemas = cursor.fetchall()

          for (schema_name,) in schemas:
            # Schema under "public"
              nested_schema_item = QStandardItem(schema_name)
              nested_schema_type = QStandardItem("Schema")
              nested_schema_item.setEditable(False)
              nested_schema_type.setEditable(False)

            # Fetch tables for this schema
              cursor.execute("""
                  SELECT table_name
                  FROM information_schema.tables
                  WHERE table_schema = %s AND table_type = 'BASE TABLE'
                  ORDER BY table_name;
              """, (schema_name,))
              tables = cursor.fetchall()

              for (table_name,) in tables:
                  table_item = QStandardItem(table_name)
                  table_type = QStandardItem("Table")
                  table_item.setEditable(False)
                  table_type.setEditable(False)
                  nested_schema_item.appendRow([table_item, table_type])

              public_item.appendRow([nested_schema_item, nested_schema_type])

        # Add public as the root node
          self.db_tree_model.appendRow([public_item, public_type])

          cursor.close()
          conn.close()
          self.statusBar().showMessage("Schema-tree under public loaded", 3000)

      except Exception as e:
          self.statusBar().showMessage(f"Error loading DB schema: {e}", 4000)
          print("Error loading DB schema:", e)



if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())