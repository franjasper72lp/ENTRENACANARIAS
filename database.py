import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

# ===============================
# DATABASE URL
# ===============================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:Fran2026@localhost:5432/entrenacanarias"
)

# ===============================
# ENGINE
# ===============================

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
