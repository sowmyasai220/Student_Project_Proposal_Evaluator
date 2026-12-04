
from flask import Flask
from config import Config
from pathlib import Path

def create_app():
    BASE_DIR = Path(__file__).resolve().parent.parent

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static")
    )

    app.config.from_object(Config)

    from app.routes import bp
    app.register_blueprint(bp)

    return app
