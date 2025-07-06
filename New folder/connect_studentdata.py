from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem, QTableWidget, QApplication, QWidget
import pandas as pd
import psycopg2
import sys

hostname = 'pg-arcng-surajchakma-arc.a.aivencloud.com'
database = 'test_database'
username = 'dbc'
pwd = 'dbc'
port_id = 16884
sql="SELECT * FROM Studentdata"

def fetch_database_data():
    try:
        with psycopg2.connect(
            host=hostname,
            dbname=database,
            user=username,
            password=pwd,
            port=port_id
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                rows = cur.fetchall()
                columns = [desc[0] for desc in cur.description]
                return pd.DataFrame(rows, columns=columns)
    except Exception as error:
        print(f"Error fetching data from the database: {error}")
        return pd.DataFrame()

class Main(QWidget):
    def __init__(self):
        super(Main, self).__init__()
        self.setWindowTitle("Display Data as DataFrame")

        layout = QVBoxLayout()
        self.setLayout(layout)

        self.table_widget = QTableWidget()
        layout.addWidget(self.table_widget)

        self.load_data()

    def load_data(self):
        
        df = fetch_database_data()
        print(df)

        if not df.empty:
            self.table_widget.setRowCount(len(df))
            self.table_widget.setColumnCount(len(df.columns))

            self.table_widget.setHorizontalHeaderLabels(df.columns)

            for row_index, row in df.iterrows():
                for col_index, value in enumerate(row):
                    self.table_widget.setItem(row_index, col_index, QTableWidgetItem(str(value)))
        else:
            print("No data to display")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Main()
    window.show()
    app.exec()