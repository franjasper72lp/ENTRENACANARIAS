print("COACH ROUTES CARGADO")

from flask import Blueprint, render_template, redirect, url_for, request, session, send_from_directory
from database import SessionLocal
from models import Athlete, Session, Race, User, Subscription
from planner import generate_block
from sqlalchemy.orm import joinedload
from services.training_service import calculate_acwr, calculate_performance_chart
from functools import wraps
import os
import stripe

stripe.api_key = "sk_test_TU_CLAVE_STRIPE"

coach_bp = Blueprint("coach", __name__)


# =========================
# TEST ROUTE
# =========================

@coach_bp.route("/TEST_ROUTE")
def test_route():
    return "TEST OK"


# =========================
# Decorador login
# =========================

def login_required(role=None):

    def wrapper(f):

        @wraps(f)
        def decorated_function(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("auth.login"))

            if role and session.get("role") != role:
                return "Acceso no autorizado"

            return f(*args, **kwargs)

        return decorated_function

    return wrapper


# =========================
# Dashboard Coach
# =========================

@coach_bp.route("/coach")
@login_required()
def dashboard():

    if session.get("role") == "athlete":
        return redirect(url_for("athlete.athlete_panel"))

    db = SessionLocal()

    total_athletes = db.query(Athlete).count()

    active_users = db.query(User).filter(
        User.role == "athlete",
        User.is_active == True
    ).count()

    active_subscriptions = db.query(Subscription).filter(
        Subscription.active == True
    ).count()

    cancelled_subscriptions = db.query(Subscription).filter(
        Subscription.active == False
    ).count()

    monthly_revenue = active_subscriptions * 20

    upcoming_races = db.query(Race).filter(
        Race.is_primary == True
    ).order_by(Race.date).all()

    db.close()

    return render_template(
        "dashboard.html",
        total_athletes=total_athletes,
        active_users=active_users,
        active_subscriptions=active_subscriptions,
        cancelled_subscriptions=cancelled_subscriptions,
        monthly_revenue=monthly_revenue,
        upcoming_races=upcoming_races
    )


# =========================
# Lista de atletas
# =========================

@coach_bp.route("/athletes")
@login_required(role="coach")
def athletes():

    db = SessionLocal()

    athletes = db.query(Athlete).options(
        joinedload(Athlete.user)
    ).all()

    db.close()

    return render_template("athletes.html", athletes=athletes)


# =========================
# Descargar formulario salud
# =========================

@coach_bp.route("/download_health_form")
@login_required(role="coach")
def download_health_form():

    return send_from_directory(
        directory=os.path.join(os.getcwd(), "static"),
        path="formulario_salud_entrena_canarias.pdf",
        as_attachment=True
    )


# =========================
# Crear atleta
# =========================

@coach_bp.route("/new_athlete", methods=["GET", "POST"])
@login_required(role="coach")
def new_athlete():

    db = SessionLocal()

    if request.method == "POST":

        athlete = Athlete(
            name=request.form["name"],
            age=request.form["age"],
            weight=request.form["weight"],
            height=request.form["height"],
            modality=request.form["modality"],
            training_days=request.form["training_days"]
        )

        db.add(athlete)
        db.commit()
        db.refresh(athlete)

        username = athlete.name.lower().replace(" ", "")
        temp_password = "Atleta2026"

        user = User(
            username=username,
            role="athlete",
            athlete_id=athlete.id,
            is_active=False
        )

        user.set_password(temp_password)

        db.add(user)
        db.commit()

        db.close()

        return redirect(url_for("coach.athletes"))

    db.close()
    return render_template("create_athlete.html")


# =========================
# Historial atleta
# =========================

@coach_bp.route("/history/<int:athlete_id>")
@login_required(role="coach")
def history(athlete_id):

    db = SessionLocal()

    sessions = db.query(Session).filter(
        Session.athlete_id == athlete_id
    ).all()

    weekly_data = {}

    for s in sessions:

        if s.week not in weekly_data:

            weekly_data[s.week] = {
                "load": 0,
                "phase": s.phase
            }

        weekly_data[s.week]["load"] += s.load

    sorted_weeks = sorted(weekly_data.keys())

    loads = [weekly_data[w]["load"] for w in sorted_weeks]

    ratio, status = calculate_acwr(loads)

    fitness, fatigue, form = calculate_performance_chart(loads)

    db.close()

    return render_template(
        "history.html",
        weekly_data=weekly_data,
        ratio=ratio,
        status=status,
        fitness=fitness,
        fatigue=fatigue,
        form=form
    )


# =========================
# Activar usuario atleta
# =========================

@coach_bp.route("/activate_user/<int:user_id>")
@login_required(role="coach")
def activate_user(user_id):

    db = SessionLocal()

    user = db.query(User).filter(User.id == user_id).first()

    if user and user.role == "athlete":

        user.is_active = True
        db.commit()

    db.close()

    return redirect(url_for("coach.athletes"))


# =========================
# Editar atleta
# =========================

@coach_bp.route("/edit_athlete/<int:athlete_id>", methods=["GET", "POST"])
@login_required(role="coach")
def edit_athlete(athlete_id):

    db = SessionLocal()

    athlete = db.query(Athlete).filter(
        Athlete.id == athlete_id
    ).first()

    if not athlete:
        db.close()
        return "Atleta no encontrado"

    if request.method == "POST":

        athlete.name = request.form["name"]
        athlete.age = request.form["age"]
        athlete.weight = request.form["weight"]
        athlete.height = request.form["height"]
        athlete.modality = request.form["modality"]

        db.commit()
        db.close()

        return redirect(url_for("coach.athletes"))

    db.close()

    return render_template("edit_athlete.html", athlete=athlete)


# =========================
# Eliminar atleta
# =========================

@coach_bp.route("/delete_athlete/<int:athlete_id>")
@login_required(role="coach")
def delete_athlete(athlete_id):

    db = SessionLocal()

    athlete = db.query(Athlete).filter(
        Athlete.id == athlete_id
    ).first()

    if not athlete:
        db.close()
        return "Atleta no encontrado"

    db.query(Session).filter(Session.athlete_id == athlete_id).delete()
    db.query(Race).filter(Race.athlete_id == athlete_id).delete()
    db.query(User).filter(User.athlete_id == athlete_id).delete()

    db.delete(athlete)
    db.commit()

    db.close()

    return redirect(url_for("coach.athletes"))


# =========================
# Lista carreras atleta
# =========================

@coach_bp.route("/races/<int:athlete_id>")
@login_required(role="coach")
def races(athlete_id):

    db = SessionLocal()

    races = db.query(Race).filter(
        Race.athlete_id == athlete_id
    ).all()

    db.close()

    return render_template(
        "races.html",
        races=races,
        athlete_id=athlete_id
    )


# =========================
# Eliminar carrera
# =========================

@coach_bp.route("/delete_race/<int:race_id>")
@login_required(role="coach")
def delete_race(race_id):

    db = SessionLocal()

    race = db.query(Race).filter(
        Race.id == race_id
    ).first()

    if not race:
        db.close()
        return redirect(url_for("coach.dashboard"))

    athlete_id = race.athlete_id

    db.delete(race)
    db.commit()

    db.close()

    return redirect(url_for("coach.races", athlete_id=athlete_id))


# =========================
# Añadir carrera
# =========================

@coach_bp.route("/add_race/<int:athlete_id>", methods=["POST"])
@login_required(role="coach")
def add_race(athlete_id):

    db = SessionLocal()

    name = request.form["name"]
    date = request.form["date"]
    is_primary = True if request.form.get("is_primary") else False

    new_race = Race(
        name=name,
        date=date,
        is_primary=is_primary,
        athlete_id=athlete_id
    )

    db.add(new_race)
    db.commit()

    db.close()

    return redirect(url_for("coach.races", athlete_id=athlete_id))


# =========================
# Editar carrera
# =========================

@coach_bp.route("/edit_race/<int:race_id>", methods=["GET", "POST"])
@login_required(role="coach")
def edit_race(race_id):

    db = SessionLocal()

    race = db.query(Race).filter(
        Race.id == race_id
    ).first()

    if not race:
        db.close()
        return redirect(url_for("coach.dashboard"))

    if request.method == "POST":

        race.name = request.form["name"]
        race.date = request.form["date"]
        race.distance = request.form["distance"]
        race.elevation = request.form["elevation"]

        db.commit()

        athlete_id = race.athlete_id

        db.close()

        return redirect(url_for("coach.races", athlete_id=athlete_id))

    db.close()

    return render_template("edit_race.html", race=race)


# =========================
# Stripe suscripción
# =========================

@coach_bp.route("/coach/subscribe")
@login_required(role="coach")
def subscribe():

    checkout_session = stripe.checkout.Session.create(

        payment_method_types=["card"],

        line_items=[{
            "price_data": {
                "currency": "eur",
                "product_data": {
                    "name": "ENTRENACANARIAS PRO"
                },
                "unit_amount": 2900
            },
            "quantity": 1
        }],

        mode="subscription",

        success_url="http://127.0.0.1:8000/payment_success",
        cancel_url="http://127.0.0.1:8000/"
    )

    return redirect(checkout_session.url)


# =========================
# Generar bloque entrenamiento
# =========================

@coach_bp.route("/block/<int:athlete_id>")
@login_required(role="coach")
def block(athlete_id):

    db = SessionLocal()

    athlete = db.query(Athlete).filter(
        Athlete.id == athlete_id
    ).first()

    if not athlete:
        db.close()
        return "Atleta no encontrado"

    last_session = db.query(Session).filter(
        Session.athlete_id == athlete_id
    ).order_by(Session.week.desc()).first()

    start_week = last_session.week + 1 if last_session else 1

    sessions_history = db.query(Session).filter(
        Session.athlete_id == athlete_id
    ).all()

    weekly_data = {}

    for s in sessions_history:

        weekly_data.setdefault(s.week, 0)
        weekly_data[s.week] += s.load

    sorted_weeks = sorted(weekly_data.keys())

    loads = [weekly_data[w] for w in sorted_weeks]

    current_ratio, _ = calculate_acwr(loads)

    race_list = db.query(Race).filter(
        Race.athlete_id == athlete_id
    ).all()

    race_date = None

    if race_list:

        primary_race = next((r for r in race_list if r.is_primary), None)

        if primary_race:
            race_date = primary_race.date

        else:

            upcoming = sorted(race_list, key=lambda r: r.date)

            if upcoming and upcoming[0].date:
                race_date = upcoming[0].date

    sessions = generate_block(
        athlete=athlete,
        start_week=start_week,
        availability=athlete.training_days,
        race_date=race_date,
        current_ratio=current_ratio
    )

    for s in sessions:

        db.add(Session(
            week=s["week"],
            type=s["type"],
            duration=s["duration"],
            rpe=s["rpe"],
            load=s["load"],
            phase=s["phase"],
            description=s["description"],
            athlete_id=athlete_id
        ))

    db.commit()
    db.close()

    return redirect(url_for("coach.history", athlete_id=athlete_id))