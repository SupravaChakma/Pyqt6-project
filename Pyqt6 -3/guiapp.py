from PyQt6.QtWidgets import QApplication, QWidget, QLineEdit, QPushButton, QTextEdit, QVBoxLayout
from PyQt6.QtGui import QIcon
class MYAPP(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("My Gui App")
        self.setWindowIcon(QIcon("qt.png"))
        self.resize(300,300)
        layout = QVBoxLayout()
        self.setLayout(layout)
        self.inputField = QLineEdit()
        button = QPushButton('&Say Hello', clicked=self.sayHello)
        #button.clicked.connect(self.clickHere)
        self.output = QTextEdit()

        layout.addWidget(self.inputField)
        layout.addWidget(button)
        layout.addWidget(self.output)
 
    def sayHello(self):
        inputText = self.inputField.text()
        self.output.setText('Hello {0}'.format(inputText))
app = QApplication([])
app.setStyleSheet('''
    QWidget{
        font-size: 25px;
    }
    QPushButton{
        font-size: 20px;
    }
''')
window = MYAPP()
window.show()
app.exec()