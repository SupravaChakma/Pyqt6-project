import psycopg2
import sqlite3 as sqlite
from PyQt6.QtCore import QObject, pyqtSignal, QRunnable

class WorkerSignals(QObject):
    finished = pyqtSignal(list, list)
    error = pyqtSignal(str)

class QueryWorker(QRunnable):
    def __init__(self, conn_data, query, signals):
        super().__init__()
        self.conn_data = conn_data
        self.query = query
        self.signals = signals

    def run(self):
        try:
            conn = None
            if "path" in self.conn_data:
                conn = sqlite.connect(self.conn_data["path"])
            else:
                conn = psycopg2.connect(
                    host=self.conn_data["host"],
                    database=self.conn_data["database"],
                    user=self.conn_data["user"],
                    password=self.conn_data["password"],
                    port=int(self.conn_data["port"])
                )

            cursor = conn.cursor()
            cursor.execute(self.query)

            if self.query.lower().strip().startswith("select"):
                results = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                self.signals.finished.emit(results, columns)
            else:
                conn.commit()
                self.signals.finished.emit([], [])

            conn.close()

        except Exception as e:
            self.signals.error.emit(str(e))