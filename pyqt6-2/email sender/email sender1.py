from PyQt6.QtWidgets import QMainWindow, QApplication
from PyQt6.uic import loadUi
import sys
from PyQt6.QtGui import QIcon
from email_sender2 import send_email
class EmailSender(QMainWindow):
    def __init__(self):
        super(EmailSender, self).__init__()
        loadUi("main1.ui", self)
        self.setWindowIcon(QIcon("qt.png"))

        self.emailButton.clicked.connect(self.send_email)

    def send_email(self):
        print("Email sent.")
        send_email(recipient=self.lineEdit.text(), email=self.textEdit.toPlainText())


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = EmailSender()
    window.show()
    app.exec()
        