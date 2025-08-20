import os
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

# Local imports
from controllers.analytics_controller import analytics_bp
from controllers.campaign_controller import campaign_bp
from utils.logger import get_logger


def create_app() -> Flask:
    load_dotenv()

    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": "*"}})

    # Register blueprints
    app.register_blueprint(analytics_bp)
    app.register_blueprint(campaign_bp)

    return app


app = create_app()
logger = get_logger(__name__)


if __name__ == "__main__":
    logger.info("Starting Flask application")
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)


