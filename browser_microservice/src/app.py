from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from src.api import get_api_views  
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.config import LOG_LEVEL

app = Flask(__name__)
api = Api(app)
cors = CORS(app)

# Use env-driven logging threshold
log = setup_logger("app", LOG_LEVEL)

@app.route("/")
def home():
    return "Kameleo Runner is alive"

for view in get_api_views():
    method_view, view_url, view_name = view
    app.add_url_rule(view_url, view_func=method_view.as_view(view_name))

if __name__ == "__main__":
    # Dev convenience only - tests/prod won’t hit this 
    # In tests we use the test server
    # We'll use gunicorn in prod
    app.run(port=5004, threaded=True, debug=True, use_reloader=True)