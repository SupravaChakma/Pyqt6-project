import sys
import re
import pandas as pd
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTreeView, QTableView, QLineEdit, QMessageBox, QTextEdit, QVBoxLayout, QWidget, QMenuBar, QToolBar, QSizePolicy, QHBoxLayout
from PyQt6.QtGui import QAction, QIcon, QStandardItemModel, QStandardItem
from PyQt6.QtCore import QEvent, Qt, QAbstractTableModel

class PandasModel(QAbstractTableModel):
    def _init_(self, data):
        super()._init_()
        self._data = data
        
    def changeEvent(self, event):
        if not self.isVisible() or not self.isValid():
          return  # Skip painting if widget isn't ready
        
        if event.type() == QEvent.Type.WindowStateChange:
            if self.isMaximized():
                print("Window maximized")  # Handle maximize
            elif self.isMinimized():
                print("Window minimized")  # Handle minimize
            elif self.isFullScreen():
                print("Window fullscreen")  # Handle fullscreen
            else:
                print("Window restored to normal")
                
        super().changeEvent(event)
        
    def rowCount(self, parent=None):
        return self._data.shape[0]

    def columnCount(self, parent=None):
        return self._data.shape[1]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            value = self._data.iloc[index.row(), index.column()]
            return str(value)
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return str(self._data.columns[section])
            return str(self._data.index[section])
        return None

class MainWindow(QMainWindow):
    def _init_(self):
        super()._init_()
        self.setWindowTitle("Database Explorer - For Personal (Non-Commercial) Use Only!")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        
        # Add a status bar as footer
        self.status = self.statusBar()
        #self.status.showMessage("This is the footer text.")
        
        # Create main widgets
        self.tree_view = QTreeView()
        self.query_input = QLineEdit()
        self.query_input.setText("procg.viscorp.database")
        self.query_input.setReadOnly(True)
        self.querytext_input = QTextEdit()
        self.result_table = QTableView()
        
        # Setup main layout
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel (1/4 width)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.tree_view)
        splitter.addWidget(left_panel)
        
        # Right panel (3/4 width)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(self.query_input)
        right_layout.addWidget(self.querytext_input)
        right_layout.addWidget(self.result_table)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([300, 900])
        self.setCentralWidget(splitter)
        
        # Initialize components
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()
        self._init_tree_model()
        #self._init_table_model()
        
        # Style table headers
        self._style_table_headers()

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        #self.exit_action.setShortcut("Ctrl+Q")
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
        #self.execute_action.triggered.connect(self._init_table_model)
        self.execute_action.triggered.connect(self.execute_sql)
        
        # self.execute1_action = QAction(QIcon("assets/execute_icon.png"),"Execute1", self)
        # self.execute1_action.triggered.connect(self.execute_action1)
        # self.execute2_action = QAction(QIcon("assets/execute_icon.png"),"Execute2", self)
        # self.execute2_action.triggered.connect(self.execute_action2)
        
    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&About")
        #about_menu.addAction(self.about_action)

    def _create_centered_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        
        # Add spacers to center the exit button
        left_spacer = QWidget()
        left_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_spacer = QWidget()
        right_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        toolbar.addWidget(left_spacer)
        
        toolbar.addAction(self.exit_action)
        toolbar.addAction(self.execute_action)
        #toolbar.addAction(self.execute1_action)
        #toolbar.addAction(self.execute2_action)
                
        toolbar.addWidget(right_spacer)
        
        self.addToolBar(toolbar)

    def _init_tree_model(self):
        model = QStandardItemModel()
        root = model.invisibleRootItem()
        
        # Sample database structure
        # = "https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com"
        db_item = QStandardItem("Connections")
        #db1 = QStandardItem(url)
        db1 = QStandardItem("books.database")
        db2 = QStandardItem("books.database2")
        
        table_item = QStandardItem("Tables")
        table1 = QStandardItem("books")
        table2 = QStandardItem("student1")
        # table3 = QStandardItem("arm_async_task_schedules")
        # table4 = QStandardItem("arm_async_task_requests")
        
        db_item.appendRows([db1, db2])
        table_item.appendRows([table1, table2])
        root.appendRows([db_item, table_item])
        
        self.tree_view.setModel(model)
        self.tree_view.expandAll()

    def _init_table_model(self):
        
        data = pd.DataFrame({
            'ID': [1],
            'title': ['My First SQL Book'],
            'author': ['marry Parker'],
            'published_date': [10, 15, 20]
        })
    
    def _init_table(self):
        
        data = pd.DataFrame()
        
        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()

        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()
    
    def show_info(self, note):
        QMessageBox.information(self, "Note", note)
    
    def execute_sql(self):
        
        self.status.showMessage(" ")
        
        import datetime
        import psycopg2
        # Sample DataFrame
        # import cdata.oracleerp as mod
        # cnxn = mod.connect("Url=https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com;User=fas40.student;Password=j7z5^zH%;")
        # cnxn = psycopg2.connect(
        #    host = 'pg-arcng-surajchakma-arc.a.aivencloud.com',
        #    dbname ='test_database',
        #    user= 'dbc',
        #    password = 'dbc',
        #    port = 16884
        #    )
        cnxn = psycopg2.connect(
                    host="pg-arcng-surajchakma-arc.a.aivencloud.com",     # or your remote host
                    port="16884",          # default PostgreSQL port
                    dbname="test_database",
                    user="dbc",
                    password="dbc"
                )
        selected_text = self.querytext_input.textCursor().selectedText()  # Get highlighted text
        sql = re.sub(r"[\u2029]+", " ", selected_text).strip()  # Replace "Unicode Paragraph Separator" with single space
        
        sql = re.sub(r"\s+", " ", sql)  # Replace multiple spaces with a single space
        
        if sql:
          
          match = re.search("SELECT ", sql)
          
          #if sql[:7].upper() == "SELECT ":
          if match:
            print(f"Query has been selected")
            
          else:
            #print("First character of selection:", sql[0])
            print(f"Select a Query")
            self.show_info("Select a Query")
            return None
          
        else:
          print(f"Select a Query")
          self.show_info("Select a Query")
          return None
          
        print(sql)
        
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("Start Time: %H:%M:%S"))
        
        self.status.showMessage("Query is being executed...")
        
        cursor = cnxn.cursor()
        try:
          
          cursor.execute(sql)
          rows = cursor.fetchall()
          
        except IndexError:
          print(f"Select Query Text")
          return None
          
        except Exception as e:
          # Handle the exception
          print(f"An error occurred: {e}")
          self.show_info(f"An error occurred: {e}")
          cursor.close()
          cnxn.close()
          # Get the current time
          now = datetime.datetime.now()
          # Print the current time
          print(now.strftime("End Time: %H:%M:%S"))
          return None
          
        # Get column names from cursor description
        columns = [column[0] for column in cursor.description]
        
        # Create Pandas DataFrame
        df = pd.DataFrame(rows, columns=columns)
        
        #for row in rows:
        #  print(row)
        cursor.close()
        cnxn.close()
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("End Time: %H:%M:%S"))
        
        # Now you can work with the DataFrame 'df'
        #print(df)
        
        data = df
        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()
        
        self.status.showMessage("The query has been successfully executed!")
        
    # def execute_action1(self):
    #     import datetime
    #     # Sample DataFrame
    #     import cdata.oracleerp as mod
    #     cnxn = mod.connect("Url=https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com;User=fas40.student;Password=j7z5^zH%;")
    #     sql = (
    #                   "SELECT s.SupplierNumber, s.Supplier, ss.SupplierSite, ss.ProcurementBU "
    #                   "FROM Suppliers s, Supplierssites ss " 
    #                   "WHERE s.SupplierId = ss.SuppliersSupplierId "
    #                   "LIMIT 1000"
    #              )
        
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("Start Time: %H:%M:%S"))
        cursor = cnxn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        
        # Get column names from cursor description
        columns = [column[0] for column in cursor.description]
        
        # Create Pandas DataFrame
        df = pd.DataFrame(rows, columns=columns)
        
        for row in rows:
          print(row)
        cursor.close()
        cnxn.close()
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("End Time: %H:%M:%S"))
        
        # Now you can work with the DataFrame 'df'
        print(df)
        
        data = df
        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()

    # def execute_action2(self):
    #     import datetime
    #     # Sample DataFrame
    #     import cdata.oracleerp as mod
    #     cnxn = mod.connect("Url=https://fa-euth-dev58-saasfademo1.ds-fa.oraclepdemos.com;User=fas40.student;Password=j7z5^zH%;")
    #     sql = (
    #                   "SELECT SupplierNumber, Supplier from Suppliers "
    #                   "LIMIT 1000"
    #              )
        
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("Start Time: %H:%M:%S"))
        cursor = cnxn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        
        # Get column names from cursor description
        columns = [column[0] for column in cursor.description]
        
        # Create Pandas DataFrame
        df = pd.DataFrame(rows, columns=columns)
        
        for row in rows:
          print(row)
        cursor.close()
        cnxn.close()
        # Get the current time
        now = datetime.datetime.now()
        # Print the current time
        print(now.strftime("End Time: %H:%M:%S"))
        
        # Now you can work with the DataFrame 'df'
        print(df)
        
        data = df
        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()

    def _style_table_headers(self):
        # Set gray background for headers
        self.result_table.horizontalHeader().setStyleSheet(
            "QHeaderView::section {"
            "   background-color: #808080;"
            "   color: white;"
            "   padding: 4px;"
            "   border: 1px solid #6c6c6c;"
            "}"
        )
        self.result_table.verticalHeader().setVisible(False)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())