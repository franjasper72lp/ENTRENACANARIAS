import requests
from models import Athlete, Session, Race, User, Subscription
from flask import Blueprint, render_template, redirect, url_for, session
from database import SessionLocal
from models import User, Session, Race, AthleteZones
from functools import wraps
from collections import defaultdict
from services.training_service import calculate_acwr, group_sessions_by_week

athlete_bp = Blueprint("athlete", __name__)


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


@athlete_bp.route("/connect_strava")
@login_required(role="athlete")
def connect_strava():

    client_id = "TU_CLIENT_ID"

    url = f"https://www.strava.com/oauth/authorize?     client_id={client_id}&response_type=code&redirect_uri=http://127.0.0.1:8000/strava_callback  &scope=activity:read"

    return redirect(url)

@athlete_bp.route("/sync_strava")
@login_required(role="athlete")
def sync_strava():

    db = SessionLocal()

    user = db.query(User).filter(User.id == session["user_id"]).first()

    token = user.strava_token

    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get(
        "https://www.strava.com/api/v3/athlete/activities",
        headers=headers
    )

    activities = response.json()

    for act in activities:

        duration = int(act["moving_time"] / 60)

        rpe = 5

        load = duration * rpe

        session = Session(
            week=1,
            type="Actividad Strava",
            duration=duration,
            rpe=rpe,
            load=load,
            phase="EXTERNAL",
            description=act["name"],
            athlete_id=user.athlete_id
        )

        db.add(session)

    db.commit()
    db.close()

    return redirect(url_for("athlete.athlete_panel"))


@athlete_bp.route("/strava_callback")
@login_required(role="athlete")
def strava_callback():

    code = request.args.get("code")

    response = requests.post(
        "https://www.strava.com/oauth/token",
        data={
            "client_id": "TU_CLIENT_ID",
            "client_secret": "TU_CLIENT_SECRET",
            "code": code,
            "grant_type": "authorization_code"
        }
    )

    data = response.json()

    access_token = data["access_token"]
    athlete_id = data["athlete"]["id"]

    db = SessionLocal()

    user = db.query(User).filter(User.id == session["user_id"]).first()

    user.strava_id = athlete_id
    user.strava_token = access_token

    db.commit()
    db.close()

    return redirect(url_for("athlete.athlete_panel"))

@athlete_bp.route("/athlete_panel")
@login_required(role="athlete")
def athlete_panel():

    db = SessionLocal()

    user = db.query(User).filter(
        User.id == session["user_id"]
    ).first()

    athlete = db.query(Athlete).filter(
        Athlete.id == user.athlete_id
    ).first()

    sessions = db.query(Session).filter(
        Session.athlete_id == athlete.id
    ).order_by(Session.week).all()

    races = db.query(Race).filter(
        Race.athlete_id == athlete.id
    ).order_by(Race.date).all()

    # Próxima carrera
    next_race = races[0] if races else None

    # Carga semanal
    weekly_load = sum([s.load for s in sessions[-7:]]) if sessions else 0

    db.close()

    return render_template(
        "athlete_panel.html",
        athlete=athlete,
        sessions=sessions,
        next_race=next_race,
        weekly_load=weekly_load
    )

    
    db.close()


from datetime import datetime, timedelta

@athlete_bp.route("/calendar")
@login_required(role="athlete")
def athlete_calendar():

    db = SessionLocal()

    user_id = session.get("user_id")

    user = db.query(User).filter(User.id == user_id).first()

    sessions = db.query(Session).filter(
        Session.athlete_id == user.athlete_id
    ).all()

    events = []

    base_date = datetime.today()

    for i, s in enumerate(sessions):

        session_date = base_date + timedelta(days=i)

        events.append({
            "title": f"{s.type} ({s.duration} min)",
            "start": session_date.strftime("%Y-%m-%d"),
            "description": s.description
        })

    db.close()

    return render_template(
        "athlete_calendar.html",
        events=events
    )