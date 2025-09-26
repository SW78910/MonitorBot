import threading, time
from werkzeug.serving import make_server
from src.app import app


class ServerThread(threading.Thread):
    """
    Test server to spin up a mini WSGI for testing.
    """
    def __init__(self, host="127.0.0.1", port=5004):
        super().__init__(daemon=True)
        self.srv = make_server(host, port, app)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self): 
        self.srv.serve_forever()

    def shutdown(self):
        self.srv.shutdown()
        self.ctx.pop()

