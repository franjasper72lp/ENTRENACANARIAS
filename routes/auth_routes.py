import os
import stripe

from flask import Blueprint, render_template, request, redirect, url_for, session
from database import SessionLocal
from models import User, Athlete, Subscription

auth_bp = Blueprint("auth", __name__)

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
print("STRIPE KEY CARGADA:", bool(stripe.api_key))

# =========================
# LOGIN
# =========================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    db = SessionLocal()

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = db.query(User).filter(User.username == username).first()

        if user and user.check_password(password) and user.is_active:
            session["user_id"] = user.id
            session["role"] = user.role
            db.close()

            if user.role == "coach":
                return redirect(url_for("coach.dashboard"))
            else:
                return redirect(url_for("athlete.athlete_panel"))

        db.close()
        return "Credenciales incorrectas o usuario inactivo"

    db.close()
    return render_template("login.html")


# =========================
# LOGOUT
# =========================

@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


# =========================
# REGISTER
# =========================

@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    db = SessionLocal()

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        modality = request.form["modality"]
        age = request.form.get("age") or None
        weight = request.form.get("weight") or None
        height = request.form.get("height") or None
        training_days = int(request.form["training_days"])

        existing_user = db.query(User).filter(User.username == email).first()
        if existing_user:
            db.close()
            return "Ya existe una cuenta con este correo."

        athlete = Athlete(
            name=name,
            age=age,
            weight=weight,
            height=height,
            modality=modality,
            training_days=training_days
        )

        db.add(athlete)
        db.commit()
        db.refresh(athlete)

        user = User(
            username=email,
            role="athlete",
            athlete_id=athlete.id,
            is_active=True
        )

        user.set_password(password)

        db.add(user)
        db.commit()
        db.refresh(user)

        session["user_id"] = user.id
        session["role"] = user.role

        db.close()

        return redirect(url_for("auth.subscribe"))

    db.close()
    return render_template("register.html")


# =========================
# SUSCRIPCIÓN ATLETA
# =========================

@auth_bp.route("/subscribe")
def subscribe():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    checkout_session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": "eur",
                "product_data": {
                    "name": "Plan Entrenamiento ENTRENACANARIAS"
                },
                "unit_amount": 2000,
                "recurring": {
                    "interval": "month"
                }
            },
            "quantity": 1
        }],
        mode="subscription",
        success_url="http://127.0.0.1:8000/payment_success",
        cancel_url="http://127.0.0.1:8000/pricing",
    )

    return redirect(checkout_session.url)


# =========================
# PAGO OK
# =========================

@auth_bp.route("/payment_success")
def payment_success():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = SessionLocal()

    existing_subscription = db.query(Subscription).filter(
        Subscription.user_id == session["user_id"],
        Subscription.active == True
    ).first()

    if not existing_subscription:
        subscription = Subscription(
            user_id=session["user_id"],
            active=True
        )
        db.add(subscription)
        db.commit()

    db.close()

    return redirect(url_for("auth.onboarding"))


# =========================
# ONBOARDING
# =========================

@auth_bp.route("/onboarding")
def onboarding():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    return render_template("onboarding.html")