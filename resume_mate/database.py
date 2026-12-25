"""Database engine and session factory, kept separate from model definitions."""
from pathlib import Path
import sys
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import sessionmaker
from .models import ApplicationQuestion, Base, Draft, EmailDraft, Job

from .settings import database_path

DATA_DIR = database_path().parent
engine = create_engine(f"sqlite:///{database_path()}")
Session = sessionmaker(engine, expire_on_commit=False)


def _resource_root() -> Path:
    """Return the source or PyInstaller bundle directory for app resources."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def reconfigure_database() -> None:
    """Rebind the shared engine and session factory to the configured SQLite file."""
    global engine
    next_path = database_path()
    next_url = f"sqlite:///{next_path}"
    if engine.url.render_as_string(hide_password=False) == next_url:
        return
    engine.dispose()
    engine = create_engine(next_url)
    Session.configure(bind=engine)

def initialize_database() -> None:
    with engine.connect() as connection:
        tracked = inspect(connection).has_table("alembic_version")
        existing_tables = set(inspect(connection).get_table_names())
    if not tracked:
        Base.metadata.create_all(engine)
        columns = {column["name"] for column in inspect(engine).get_columns("email_drafts")}
        with engine.begin() as connection:
            if "job_role" not in columns:
                connection.execute(text("ALTER TABLE email_drafts ADD COLUMN job_role VARCHAR(300) NOT NULL DEFAULT ''"))
            if "job_company" not in columns:
                connection.execute(text("ALTER TABLE email_drafts ADD COLUMN job_company VARCHAR(300) NOT NULL DEFAULT ''"))
    _run_migrations("head" if not existing_tables else "0001_current_schema")
    with Session.begin() as session:
        for job in session.scalars(select(Job).where(Job.stage == "Processing")):
            job.stage = "Queue"
        # Place previously created Gmail drafts in the same stage as new ones.
        drafted_jobs = select(EmailDraft.job_id).where(EmailDraft.status == "Gmail draft")
        for job in session.scalars(select(Job).where(Job.stage == "Processed", Job.id.in_(drafted_jobs))):
            job.stage = "Email drafted"
        for job in session.scalars(select(Job).where(Job.questions != "")):
            if not job.application_questions:
                job.application_questions.append(ApplicationQuestion(position=0, question=job.questions, answer=""))
                job.questions = ""


def _run_migrations(initial_revision: str) -> None:
    """Bootstrap existing databases at the current baseline, then apply revisions."""
    resource_root = _resource_root()
    config = Config(str(resource_root / "alembic.ini"))
    config.set_main_option("script_location", str(resource_root / "migrations"))
    config.set_main_option("sqlalchemy.url", engine.url.render_as_string(hide_password=False).replace("%", "%%"))
    with engine.connect() as connection:
        has_version_table = inspect(connection).has_table("alembic_version")
    if not has_version_table:
        command.stamp(config, initial_revision)
    command.upgrade(config, "head")
