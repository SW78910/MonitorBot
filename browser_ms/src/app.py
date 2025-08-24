from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from api import get_all_views  # trust this exists in your infra
from error_handling.logging.logging_config import setup_logger

app = Flask(__name__)
api = Api(app)
cors = CORS(app)

log = setup_logger("app")

@app.route("/")
def home():
    return "Kameleo Runner is alive"

for view in get_all_views():
    method_view, view_url, view_name = view
    app.add_url_rule(view_url, view_func=method_view.as_view(view_name))

if __name__ == "__main__":
    app.run(use_reloader=True, port=5004, threaded=True, debug=True)
