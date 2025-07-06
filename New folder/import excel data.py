from PyQt6.QtWidgets import QApplication, QWidget, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QHBoxLayout, QVBoxLayout
from PyQt6.QtCore import Qt
import pandas as pd 
from PyQt6.QtGui import QIcon


class MYApp(QWidget):
    def __init__(self):
        super().__init__()
        self.window_width, self.window_height = 700, 500
        self.resize(self.window_width, self.window_height)
        self.setWindowIcon(QIcon("qt.png"))

        layout = QVBoxLayout()
        self.setLayout(layout)

        self.table = QTableWidget()
        layout.addWidget(self.table)

        self.button = QPushButton('&Load Data')
        self.button.clicked.connect(lambda _, xl_path=excel_file_path, sheet_name=worksheet_name: self.loadEXcelData(xl_path, sheet_name))
        layout.addWidget(self.button)
    def loadEXcelData(self, excel_file, worksheet_name):
        df = pd.read_excel(excel_file, worksheet_name)
        if df.size == 0:
            return
        df.fillna('', inplace=True)
        self.table.setRowCount(df.shape[0])
        self.table.setColumnCount(df.shape[1])
        self.table.setHorizontalHeaderLabels(df.columns)

        for row in df.iterrows():
            values = row[1]
            for col_index, value in enumerate(values):
                if  isinstance(value, (float, int)):
                    value = '{0:0,.0f}',format(value)
                tableItem = QTableWidgetItem(str(value))
                self.table.setItem(row[0], col_index, tableItem)
            self.table.setColumnWidth(2,300)
        

if __name__ == '__main__':
    excel_file_path = 'C:/Users/suprava chakma/OneDrive/Documents/Pyqt/Real state sheet.xlsx'
    worksheet_name = 'Sheet1'
    app = QApplication([])
    app.setStyleSheet('''
        QWidget {
            font-size: 17px;
        }
    ''')
    
    window = MYApp()
    window.show()
    app.exec()
    
# import pandas as pd

# excel_file_path = 'C:/Users/suprava chakma/OneDrive/Documents/Pyqt/Real state sheet.xlsx'

# # List all available sheet names
# sheet_names = pd.ExcelFile(excel_file_path).sheet_names
# print(sheet_names)

