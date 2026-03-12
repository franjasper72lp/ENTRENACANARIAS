from models import Subscription
from flask import Blueprint, render_template, request, redirect, url_for, session
from database import SessionLocal
from models import User
import stripe

auth_bp = Blueprint("auth", __name__)

# =========================
# CONFIGURACIÓN STRIPE
# =========================

stripe.api_key = "sk_test_51T7fCeCbJu9KvFyFIJqBePTTgZkPLa0zprqRfwGheN2D0wmDPiTj6RJTSgHhvvL6lWChdfdxFG7tl0WZxzVpweZU00H5MTnTTI"



@auth_bp.route("/payment_success")
def payment_success():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = SessionLocal()

    subscription = Subscription(
        user_id=session["user_id"],
        active=True
    )

    db.add(subscription)
    db.commit()

    db.close()

    return redirect(url_for("athlete.athlete_panel"))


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
# CANCELAR SUSCRIPCION
# =========================

@auth_bp.route("/cancel_subscription")
def cancel_subscription():

    db = SessionLocal()

    user_id = session.get("user_id")

    subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id,
        Subscription.active == True
    ).first()

    if subscription:

        stripe.Subscription.delete(
            subscription.stripe_subscription_id
        )

        subscription.active = False

        db.commit()

    db.close()

    return redirect(url_for("athlete.athlete_panel"))


# =========================
# REGISTRO
# =========================

@auth_bp.route("/register", methods=["GET","POST"])
def register():

    db = SessionLocal()

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        user = User(
            username=username,
            role="athlete",
            is_active=False
        )

        user.set_password(password)

        db.add(user)
        db.commit()

        db.close()

        return redirect(url_for("auth.subscribe"))

    db.close()

    return render_template("register.html")



# =========================
# LOGOUT
# =========================

@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


# =========================
# SUSCRIPCIÓN ATLETA
# =========================

@auth_bp.route("/subscribe")
def subscribe():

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

        success_url="http://127.0.0.1:8000/login",
        cancel_url="http://127.0.0.1:8000/login",

    )

    return redirect(checkout_session.url)


from flask import request
from models import Subscription
import stripe


@auth_bp.route("/stripe_webhook", methods=["POST"])
def stripe_webhook():

    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")

    endpoint_secret = "whsec_cc5ed568fc9a23a784d6021b5830146cdc03a4b7d619c946ca175145390d558"

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )

    except Exception as e:
        return str(e), 400


    # =========================
    # PAGO COMPLETADO
    # =========================

    if event["type"] == "checkout.session.completed":

        session = event["data"]["object"]

        customer_id = session["customer"]
        subscription_id = session["subscription"]

        db = SessionLocal()

        subscription = Subscription(
            stripe_customer_id=customer_id,
            stripe_subscription_id=subscription_id,
            active=True
        )

        db.add(subscription)
        db.commit()
        db.close()

    return "", 200