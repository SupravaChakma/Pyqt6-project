from PyQt6.QtWidgets import QApplication
from PyQt6.QtSql import QSqlDatabase
import sys
import psycopg2
def connectToDB(self):
 hostname = 'pg-arcng-surajchakma-arc.a.aivencloud.com'
 database = 'test_database'
 username = 'dbc'
 pwd = 'dbc'
 port_id = 16884
 conn = psycopg2.connect(
              host = hostname,
              dbname = database,
              user = username,
              password = pwd,
              port = port_id)
    


 conn.close()

app = QApplication([])

print(connectToDB())

sys.exit(app.exec())