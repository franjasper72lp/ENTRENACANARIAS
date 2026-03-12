import uuid
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
from database import Base
from datetime import datetime


# =====================================================
# ATHLETE
# =====================================================

class Athlete(Base):
    __tablename__ = "athletes"
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    age = Column(Integer)
    weight = Column(Float)
    height = Column(Float)

    training_days = Column(Integer, default=4)

    user = relationship("User", back_populates="athlete", uselist=False)
    sessions = relationship("Session", back_populates="athlete")
    races = relationship("Race", back_populates="athlete")
    modality = Column(String)


# =====================================================
# SESSION
# =====================================================

class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    week = Column(Integer)
    type = Column(String)
    duration = Column(Integer)
    rpe = Column(Integer)
    load = Column(Integer)
    phase = Column(String)
    description = Column(String)  # 👈 AÑADIR ESTA

    athlete_id = Column(Integer, ForeignKey("athletes.id"))
    athlete = relationship("Athlete", back_populates="sessions")

# =====================================================
# RACE
# =====================================================

class Race(Base):
    __tablename__ = "races"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    date = Column(String)
    distance = Column(String)
    elevation = Column(String)

    is_primary = Column(Boolean, default=False)

    manual_cycle_weeks = Column(Integer, nullable=True)

    athlete_id = Column(Integer, ForeignKey("athletes.id"))
    athlete = relationship("Athlete", back_populates="races")


# =====================================================
# METRICAS
# =====================================================

class AthleteMetrics(Base):
    __tablename__ = "athlete_metrics"

    id = Column(Integer, primary_key=True)
    athlete_id = Column(Integer, ForeignKey("athletes.id"))

    fc_rest = Column(Integer)
    fc_max = Column(Integer)

    km_test_time = Column(Float)  # en minutos
    km_test_fc_avg = Column(Integer)
    km_test_fc_max = Column(Integer)

    created_at = Column(DateTime, default=datetime.utcnow)

# =====================================================
# ZONAS 
# =====================================================

class AthleteZones(Base):
    __tablename__ = "athlete_zones"

    id = Column(Integer, primary_key=True)
    athlete_id = Column(Integer, ForeignKey("athletes.id"))

    z1_min = Column(Integer)
    z1_max = Column(Integer)
    z2_min = Column(Integer)
    z2_max = Column(Integer)
    z3_min = Column(Integer)
    z3_max = Column(Integer)
    z4_min = Column(Integer)
    z4_max = Column(Integer)
    z5_min = Column(Integer)
    z5_max = Column(Integer)

    calculated_at = Column(DateTime, default=datetime.utcnow)


# =====================================================
# USER
# =====================================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), unique=True, nullable=True)
    is_active = Column(Boolean, default=False)
    token = Column(String, default=lambda: str(uuid.uuid4()))

    athlete = relationship("Athlete", back_populates="user")

    # 🔐 Guardar contraseña
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    # 🔐 Verificar contraseña
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    strava_id = Column(String, nullable=True)
    strava_token = Column(String, nullable=True)


# =====================================================
# MODELO DE SUSCRIPCION
# =====================================================

from datetime import datetime

class Subscription(Base):

    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    stripe_customer_id = Column(String)
    stripe_subscription_id = Column(String)

    active = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)



