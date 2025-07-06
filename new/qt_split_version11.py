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
        # vertical_splitter.addWidget(self.add_category_btn)

        # Left-Top (TreeView)
        # text_edit = QTextEdit()
        # text_edit.setPlaceholderText("Connections...")
        # vertical_splitter.addWidget(text_edit)

        # Left-Bottom (TableView)
        # table_view = QTableView()
        # vertical_splitter.addWidget(table_view)
        self.tree_view = QTreeView()
        model = QFileSystemModel()
        model.setRootPath(QDir.rootPath())
        self.tree_view.setModel(model)
        self.tree_view.setRootIndex(model.index(QDir.homePath()))
        vertical_splitter.addWidget(self.tree_view)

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

    # def add_tab(self, title=None):
    #     """Create a new tab with vertical splitter"""
    #     # Generate default title if not provided
    #     if title is None:
    #         title = f"Worksheet {self.tab_widget.count() + 1}"

    #     # Create container widget
    #     tab_content = QWidget(self.tab_widget)
    #     layout = QVBoxLayout(tab_content)
    #     layout.setContentsMargins(0, 0, 0, 0)

    #     query_input = QLineEdit()
    #     query_input.setText(
    #         "[Selected Connection] https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com")
    #     layout.addWidget(query_input)

    #     # query_input.setObjectName("query_input")
    #     # table_view.setObjectName("result_table")

    #     # Vertical splitter
    #     vertical_splitter = QSplitter(Qt.Orientation.Vertical)

    #     # Top - Text Edit
    #     text_edit = QTextEdit()
    #     text_edit.setPlaceholderText(" Write your SQL Query...")
    #     vertical_splitter.addWidget(text_edit)

    #     # Bottom - Table View
    #     table_view = QTableView()

    #     layout.addWidget(vertical_splitter)

    #     tab_index = self.tab_widget.addTab(
    #         tab_content, f"Worksheet {self.tab_widget.count() + 1}")
    #     # tab_index = self.tab_widget.addTab(tab_content, f"Worksheet {self.tab_widget.tabText(index)[10:] + 1}")
    #     self.tab_widget.setCurrentIndex(tab_index)
    #     # self.tab_widget.addTab(tab_content, "Worksheet {tab_index}")

    #     # Set initial splitter proportions

    #     vertical_splitter.setSizes([300, 300])
    def add_tab(self):
        tab_content = QWidget(self.tab_widget)
        layout = QVBoxLayout(tab_content)
        layout.setContentsMargins(0, 0, 0, 0)

        # query_input = QLineEdit()
        # query_input.setText(
        #     "[Selected Connection] https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com")

        # query_input.setObjectName("query_input")
        # layout.addWidget(query_input)

        # vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        # query_input = QComboBox()
        # query_input.addItems(['Option1', 'Option2', 'Option3', 'Option4'])
        # layout.addWidget(query_input)
        # vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        db_combo_box = QComboBox()
        db_combo_box.setObjectName("db_combo_box")
        layout.addWidget(db_combo_box)
        self.load_joined_items(db_combo_box)  # use joined hierarchy loader

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)

        #  text_edit
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write your SQL query here...")
        text_edit.setObjectName("query_editor")
        # db_path = "hierarchy.db"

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

    def close_tab(self, index):
        """Close tab with protection for last tab"""

        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(index)
        else:
            self.statusBar().showMessage("Must keep at least one tab", 3000)

    def load_data(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Object Explorer"])

        conn = sqlite.connect('hierarchy2.db')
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
        # self.tree_view.expandAll()

    # def item_clicked(self, index: QModelIndex):
    #     item = self.model.itemFromIndex(index)
    #     depth = self.get_item_depth(item)

    #     if depth == 3:
    #         print(f"Third-level item clicked: {item.text()}")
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
        print("show_context_menu - begin")
        # index = self.tree_view.indexAt(pos)
        index = self.tree.indexAt(pos)
        if not index.isValid():
            print("show_context_menu - return")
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
            add_item = QAction("New Connection", self)
            add_item.triggered.connect(lambda: self.add_item(item))
            menu.addAction(add_item)

            delete = QAction("Delete Group", self)
            delete.triggered.connect(lambda: self.delete_subcategory(item))
            menu.addAction(delete)

        elif depth == 3:  # Item
            delete = QAction("Delete Connection", self)
            delete.triggered.connect(lambda: self.delete_item(item))
            menu.addAction(delete)

        # menu.exec(self.tree_view.viewport().mapToGlobal(pos))
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def add_category(self):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy2.db')
            c = conn.cursor()
            c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.load_data()

    def add_subcategory(self, parent_item):
        name, ok = QInputDialog.getText(self, "New Group", "Group name:")
        if ok and name:
            conn = sqlite.connect('hierarchy2.db')
            c = conn.cursor()
            c.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)",
                      (name, parent_item.data(Qt.ItemDataRole.UserRole)))
            conn.commit()
            conn.close()
            self.load_data()

    def add_item(self, parent_item):
        name, ok = QInputDialog.getText(
            self, "New Connection", "Connection Name:")
        if ok and name:
            conn = sqlite.connect('hierarchy2.db')
            c = conn.cursor()
            c.execute("INSERT INTO items (name, subcategory_id) VALUES (?, ?)",
                      (name, parent_item.data(Qt.ItemDataRole.UserRole)))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_category(self, item):
        reply = QMessageBox.question(
            self, "Delete Category",
            "This will delete all Groups and Connections! Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite.connect('hierarchy2.db')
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
            conn = sqlite.connect('hierarchy2.db')
            c = conn.cursor()
            subcat_id = item.data(Qt.ItemDataRole.UserRole)

            c.execute("DELETE FROM items WHERE subcategory_id=?", (subcat_id,))
            c.execute("DELETE FROM subcategories WHERE id=?", (subcat_id,))

            conn.commit()
            conn.close()
            self.load_data()

    def delete_item(self, item):
        conn = sqlite.connect('hierarchy2.db')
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

        selected = db_combo_box.currentText().strip()
        query = query_editor.toPlainText().strip()

        if not selected or not query:
            self.status.showMessage("Database or query is empty", 3000)
            return

        try:
            conn = None
            cursor = None

            # Detect format: Category -> Group -> Name -> host -> db -> user -> pass -> port
            parts = [p.strip() for p in selected.split("->")]

            if len(parts) >= 8:
                # PostgreSQL connection (from combo box selection)
                host = parts[3]
                database = parts[4]
                user = parts[5]
                password = parts[6]
                port = parts[7]

                conn = psycopg2.connect(
                    host=host,
                    database=database,
                    user=user,
                    password=password,
                    port=int(port)
                )
                cursor = conn.cursor()

                # Optional: set schema if you want
                cursor.execute("SET search_path TO lima;")

            elif selected.endswith(".db"):
                # SQLite fallback
                conn = sqlite.connect("hierarchy2.db")
                cursor = conn.cursor()

            else:
                self.status.showMessage(
                    "Unknown database type or format", 4000)
                return

            # Execute the query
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
            # Show pop-up error box
            QMessageBox.critical(self, "Query Execution Error", str(e))

    # def load_joined_items(self, combo_box):
    #     import sqlite3  # Ensure sqlite3 is imported

    # try:
    #     # Establish connection to the database
    #     conn = SQLite3.connect("hierarchy.db")
    #     cursor = conn.cursor()

    #     # Execute the SQL query to fetch hierarchical data
    #     cursor.execute("""
    #         SELECT
    #             c.name || ' -> ' || sc.name || ' -> ' || i.name AS full_name,
    #             i.host AS host,
    #             i.database AS database_name,
    #             i.user AS username,
    #             i.password AS password,
    #             i.port AS port
    #         FROM
    #             categories c
    #         LEFT JOIN
    #             subcategories sc ON sc.category_id = c.id
    #         LEFT JOIN
    #             items i ON i.subcategory_id = sc.id;
    #     """)

    #     # Fetch all rows
    #     rows = cursor.fetchall()

    #     # Clear the combo box before populating new data
    #     combo_box.clear()

    #     # Add each 'full_name' value to the combo box
    #     for row in rows:
    #         full_name = row[0]  # 'full_name' is the first column in the result
    #         if full_name:  # Ensure the value is not None
    #             combo_box.addItem(full_name)

    #     # Close the connection
    #     conn.close()

    #     # Display a status message
    #     self.status.showMessage(
    #         f"Loaded {len(rows)} hierarchical items", 3000)

    # except sqlite3.Error as e:
    #     # Handle database errors specifically
    #     self.status.showMessage(
    #         f"Database error while loading joined items: {e}", 4000)
    # except Exception as e:
    #     # Handle any other unexpected errors
    #     self.status.showMessage(
    #         f"Error loading joined items: {e}", 4000)
    # finally:
    #     # Ensure the connection is closed in case of an error
    #     if 'conn' in locals() and conn:
    #         conn.close()

    def load_joined_items(self, combo_box):
        try:
            conn = sqlite.connect("hierarchy2.db")
            cursor = conn.cursor()

        #     cursor.execute("""
        #        SELECT
        #         c.name || ' -> ' || sc.name || ' -> ' || i.name AS full_name
        #        FROM categories c
        #        LEFT JOIN subcategories sc ON sc.category_id = c.id
        #        LEFT JOIN items i ON i.subcategory_id = sc.id;
        # """)

            cursor.execute("""
        SELECT 
        c.name || 
        COALESCE(' -> ' || sc.name, '') || 
        COALESCE(' -> ' || i.name, '') || 
        COALESCE(' -> ' || i.host, '') || 
        COALESCE(' -> ' || i.database, '') || 
        COALESCE(' -> ' || i.user, '') || 
        COALESCE(' -> ' || i.password, '') || 
        COALESCE(' -> ' || i.port, '') AS full_name
    FROM 
        categories c
    LEFT JOIN 
        subcategories sc ON sc.category_id = c.id
    LEFT JOIN 
        items i ON i.subcategory_id = sc.id;
""")

            rows = cursor.fetchall()
            combo_box.clear()
            for row in rows:
                if row[0]:
                    combo_box.addItem(row[0])

            conn.close()
            self.status.showMessage(
                f"Loaded{len(rows)} hierarchical items", 3000)

        except Exception as e:
            self.status.showMessage(
                f"Error loading joined items: {e}", 4000)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
