import sys
import re
import pandas as pd
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter, QTableView, QMessageBox, QTextEdit, QVBoxLayout, QWidget, QToolBar, QSizePolicy
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtCore import QEvent, Qt, QAbstractTableModel
class PandasModel(QAbstractTableModel):
    def __init__(self, data):
        super().__init__()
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
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DfSQL")
        self.setWindowIcon(QIcon("assets/dfsql_icon.png"))
        self.setGeometry(100, 100, 900, 450)
        self.status = self.statusBar()
        self.querytext_input = QTextEdit()
        self.result_table = QTableView()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        # left_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.querytext_input)
        main_splitter.addWidget(left_panel)

        #right_splitter = QSplitter(Qt.Orientation.Horizontal)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(self.result_table)
        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([300, 900])

        # Initialize components
        self._create_actions()
        self._create_menu()
        self._create_centered_toolbar()
        #self._init_tree_model()
        #self._init_table_model()
        
        # Style table headers
        self._style_table_headers()

    def _create_actions(self):
        self.exit_action = QAction(QIcon("assets/exit_icon.png"),"Exit", self)
        self.exit_action.triggered.connect(self.close)
        
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
        self.execute_action.triggered.connect(self.execute_sql)
        
    def _create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.exit_action)
        
        actions_menu = menubar.addMenu("&Actions")
        actions_menu.addAction(self.execute_action)
        
        about_menu = menubar.addMenu("&About")
        about_menu.addAction(self.execute_action)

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
        
        toolbar.addWidget(right_spacer)
        
        self.addToolBar(toolbar)

    def _init_table_model(self):
        
        data = pd.DataFrame({
            'ID': [101, 102, 103, 104],
            'Product': ['Laptop', 'Monitor', 'Keyboard', 'Mouse'],
            'Price': [999.99, 249.99, 59.99, 29.99],
            'Stock': [10, 15, 20, 30]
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
        cnxn = psycopg2.connect(
                    host="pg-arcng-surajchakma-arc.a.aivencloud.com",     
                    port="16884",          
                    dbname="test_database",
                    user="dbc",
                    password="dbc"
                )
           
        selected_text = self.querytext_input.textCursor().selectedText()  
        sql = re.sub(r"[\u2029]+", " ", selected_text).strip()  
        
        sql = re.sub(r"\s+", " ", sql) 
        
        if sql:
          
          match = re.search("SELECT ", sql)
          
         
          if match:
            print(f"Query has been selected")
            
          else:
            
            print(f"Select a Query")
            self.show_info("Select a Query")
            return None
          
        else:
          print(f"Select a Query")
          self.show_info("Select a Query")
          return None
          
        print(sql)
        
        
        now = datetime.datetime.now()
       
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
          
          print(f"An error occurred: {e}")
          self.show_info(f"An error occurred: {e}")
          cursor.close()
          cnxn.close()
          
          now = datetime.datetime.now()
         
          print(now.strftime("End Time: %H:%M:%S"))
          return None
          
        
        columns = [column[0] for column in cursor.description]
        
       
        df = pd.DataFrame(rows, columns=columns)
        
        
        cursor.close()
        cnxn.close()
        
        now = datetime.datetime.now()
       
        print(now.strftime("End Time: %H:%M:%S"))
        
        data = df
        model = PandasModel(data)
        self.result_table.setModel(model)
        self.result_table.resizeColumnsToContents()
        
        self.status.showMessage("The query has been successfully executed!")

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
