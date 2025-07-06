import sys
from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal, pyqtSlot, Qt
from PyQt6.QtWidgets import (QApplication, QMainWindow, QSplitter, QPushButton, QComboBox, QTextEdit, 
                                              QTabWidget, QVBoxLayout, QWidget, QTableWidget, QTableWidgetItem, QToolBar, QHeaderView)
from PyQt6.QtGui import QAction, QIcon

class WorkerSignals(QObject):
    result = pyqtSignal(str, list)  # query_id, results
    error = pyqtSignal(str, str)    # query_id, error message

class SQLWorker(QRunnable):
    def __init__(self, query_id, db_name, query):
        super().__init__()
        self.query_id = query_id
        self.db_name = db_name
        self.query = query
        self.signals = WorkerSignals()

    @pyqtSlot()
    def run(self):
        import sqlite3
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute(self.query)
            results = cursor.fetchall()
            
            # Get column names
            col_names = [description[0] for description in cursor.description]
            full_results = [col_names] + results
            
            self.signals.result.emit(self.query_id, full_results)
            
        except Exception as e:
            self.signals.error.emit(self.query_id, str(e))
        finally:
            cursor.close()
            conn.close()

class QueryTab(QWidget):
    def __init__(self, query_id, db_name):
        super().__init__()
        self.query_id = query_id
        self.db_name = db_name
        
        # Main layout
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)
        
        self.cnxn_options = QComboBox()
        self.cnxn_options.addItems(['One', 'Two', 'Three'])
        
        # Connect signals to the methods.
        self.cnxn_options.activated.connect(self.activated)
        self.cnxn_options.currentTextChanged.connect(self.text_changed)
        self.cnxn_options.currentIndexChanged.connect(self.index_changed)
        
        self.layout.addWidget(self.cnxn_options)
        
        # Splitter for input/output
        self.splitter = QSplitter()
        self.splitter.setOrientation(Qt.Orientation.Vertical)
        self.layout.addWidget(self.splitter)
        
        # Query Input
        self.input = QTextEdit()
        self.input.setPlainText("SELECT * FROM users")  # Default query
        self.splitter.addWidget(self.input)
        
        # Results Table
        self.table = QTableWidget()
        self.table.setColumnCount(0)
        self.table.setRowCount(0)
        self.splitter.addWidget(self.table)
        
        # Adjust splitter sizes
        self.splitter.setSizes([200, 400])
        
    def activated(Self, index):
        print("Activated index:", index)
    
    def text_changed(self, s):
        print("Text changed:", s)
    
    def index_changed(self, index):
        print("Index changed", index)
    
    def run_query(self):
        query = self.input.toPlainText().strip()
        if not query:
            return
            
        worker = SQLWorker(self.query_id, self.db_name, query)
        worker.signals.result.connect(self.handle_result)
        worker.signals.error.connect(self.handle_error)
        
        QThreadPool.globalInstance().start(worker)
        
    def handle_result(self, query_id, data):
        if query_id != self.query_id:
            return
            
        # First row contains column names
        headers = data[0]
        rows = data[1:]
        
        self.table.setColumnCount(len(headers))
        self.table.setRowCount(len(rows))
        self.table.setHorizontalHeaderLabels(headers)
        
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                self.table.setItem(row_idx, col_idx, item)
        
        # Adjust columns
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

    def handle_error(self, query_id, error):
        if query_id != self.query_id:
            return
            
        self.table.clear()
        self.table.setRowCount(1)
        self.table.setColumnCount(1)
        self.table.setItem(0, 0, QTableWidgetItem(f"Error: {error}"))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Configure global thread pool
        QThreadPool.globalInstance().setMaxThreadCount(4)
        
        self.setWindowTitle("SQL Workbench (with Multithreading)")
        self.setGeometry(100, 100, 800, 600)
        
        # Create toolbar
        self.toolbar = QToolBar()
        self.addToolBar(self.toolbar)
        
        # Add query button to toolbar
        #self.execute_action = QAction("Execute", self)
        self.execute_action = QAction(QIcon("assets/execute_icon.png"),"Execute", self)
        self.execute_action.triggered.connect(self.execute_current_query)
        self.toolbar.addAction(self.execute_action)
        
        # Tab system
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        
        # Add initial tabs
        self.add_query_tab("Query 1")
        self.add_query_tab("Query 2")
        self.add_query_tab("Query 3")

    def add_query_tab(self, name):
        new_tab = QueryTab(name, "example.db")
        self.tabs.addTab(new_tab, name)
        
    def execute_current_query(self):
        current_tab = self.tabs.currentWidget()
        if isinstance(current_tab, QueryTab):
            current_tab.run_query()

if __name__ == "__main__":
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
