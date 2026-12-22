"""Database engine and session factory, kept separate from model definitions."""
from pathlib import Path
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import sessionmaker
from .models import ApplicationQuestion, Base, Draft, EmailDraft, Job

from .settings import database_path

DATA_DIR = database_path().parent
engine = create_engine(f"sqlite:///{database_path()}")
Session = sessionmaker(engine, expire_on_commit=False)

def initialize_database() -> None:
    Base.metadata.create_all(engine)
    columns = {column["name"] for column in inspect(engine).get_columns("email_drafts")}
    with engine.begin() as connection:
        if "job_role" not in columns:
            connection.execute(text("ALTER TABLE email_drafts ADD COLUMN job_role VARCHAR(300) NOT NULL DEFAULT ''"))
        if "job_company" not in columns:
            connection.execute(text("ALTER TABLE email_drafts ADD COLUMN job_company VARCHAR(300) NOT NULL DEFAULT ''"))
    with Session.begin() as session:
        for job in session.scalars(select(Job).where(Job.stage == "Processing")):
            job.stage = "Queue"
        for job in session.scalars(select(Job).where(Job.questions != "")):
            if not job.application_questions:
                job.application_questions.append(ApplicationQuestion(position=0, question=job.questions, answer=""))
                job.questions = ""
