from pathlib import Path

from flask import Flask, render_template

try:
    from backend.api import api
except ModuleNotFoundError:  # pragma: no cover
    from api import api


BASE_DIR = Path(__file__).resolve().parents[1]


def create_app():
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "frontend" / "templates"),
        static_folder=str(BASE_DIR / "frontend" / "static"),
    )
    app.config["UPLOAD_FOLDER"] = str(BASE_DIR / "uploads")
    app.register_blueprint(api)

    @app.route("/")
    def index():
        return render_template("index.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
