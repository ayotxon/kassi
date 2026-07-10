from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import config
import logging

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = config.DATABASE_URL
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    # PostgreSQL : pas de check_same_thread, pool adapté
    return create_engine(url, pool_pre_ping=True)

engine = _build_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialise la base de données et crée les tables si elles n'existent pas."""
    from database.models import Vendor, Transaction, SavingsLog  # noqa: F401
    Base.metadata.create_all(bind=engine)
    logger.info("Base de données initialisée avec succès.")


def get_db():
    """Générateur de session DB pour les dépendances FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
