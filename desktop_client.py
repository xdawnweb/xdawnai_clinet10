"""Desktop client for Xdawn AI (run on your own computer, not inside the Space).
pip install -r requirements-desktop.txt && python desktop_client.py
Note: each message is sent on its own (the API call does not carry the history)."""
import sys

from gradio_client import Client
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLineEdit, QPushButton,
                               QTextEdit, QVBoxLayout, QWidget)

SPACE = "xdawnweb/xdawnai_clinet10"


class Worker(QThread):
    done = Signal(str)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            result = Client(SPACE).predict({"text": self.text, "files": []}, api_name="/chat")
            self.done.emit(str(result))
        except Exception as e:
            self.done.emit(f"Error: {e}")


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Xdawn AI - Client 1.0")
        self.log = QTextEdit(readOnly=True)
        self.box = QLineEdit(placeholderText="Message…")
        self.btn = QPushButton("Send")
        row = QHBoxLayout()
        row.addWidget(self.box)
        row.addWidget(self.btn)
        col = QVBoxLayout(self)
        col.addWidget(self.log)
        col.addLayout(row)
        self.btn.clicked.connect(self.send)
        self.box.returnPressed.connect(self.send)
        self.resize(560, 640)

    def send(self):
        text = self.box.text().strip()
        if not text:
            return
        self.box.clear()
        self.btn.setEnabled(False)
        self.log.append(f"<b>You:</b> {text}")
        self.w = Worker(text)
        self.w.done.connect(self.show_reply)
        self.w.start()

    def show_reply(self, reply):
        self.log.append(f"<b>Xdawn AI:</b> {reply}<br>")
        self.btn.setEnabled(True)


app = QApplication(sys.argv)
win = Window()
win.show()
sys.exit(app.exec())
