from flask import Flask, render_template, request
from database import Base, engine
from routes.auth_routes import auth_bp
from routes.coach_routes import coach_bp
from routes.athlete_routes import athlete_bp

import os
import stripe



def create_app():

    app = Flask(__name__)

    app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")

    stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")


    # =========================
    # CONFIGURACIÓN
    # =========================

    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # cambiar a True cuando uses HTTPS
    )

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    # =========================
    # CREAR TABLAS
    # =========================

    Base.metadata.create_all(bind=engine)

    # =========================
    # RUTAS PÚBLICAS
    # =========================

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/pricing")
    def pricing():
        return render_template("pricing.html")

    @app.route("/contact", methods=["GET", "POST"])
    def contact():

        if request.method == "POST":

            name = request.form["name"]
            email = request.form["email"]
            subject = request.form["subject"]
            message = request.form["message"]

            print("CONTACTO NUEVO")
            print(name, email, subject, message)

            return "Mensaje enviado correctamente"

        return render_template("contact.html")

    # =========================
    # VARIABLES GLOBALES PARA TEMPLATES
    # =========================

    @app.context_processor
    def inject_public_config():
        return {
            "google_form_url": "https://forms.gle/RxZpoEc5spinXq6n6"
        }

    # =========================
    # REGISTRAR BLUEPRINTS
    # =========================

    app.register_blueprint(auth_bp)
    app.register_blueprint(coach_bp)
    app.register_blueprint(athlete_bp)

    return app


# =========================
# ARRANQUE APP
# =========================

app = create_app()

print(app.url_map)

if __name__ == "__main__":
    print("ENTRENACANARIAS PRO HR arrancando en http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000, debug=True)