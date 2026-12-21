"""Database engine and session factory, kept separate from model definitions."""
from pathlib import Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from .models import ApplicationQuestion, Base, Draft, EmailDraft, Job

from .settings import database_path

DATA_DIR = database_path().parent
engine = create_engine(f"sqlite:///{database_path()}")
Session = sessionmaker(engine, expire_on_commit=False)

def initialize_database() -> None:
    Base.metadata.create_all(engine)
    with Session.begin() as session:
        for job in session.scalars(select(Job).where(Job.stage == "Processing")):
            job.stage = "Queue"
        for job in session.scalars(select(Job).where(Job.questions != "")):
            if not job.application_questions:
                job.application_questions.append(ApplicationQuestion(position=0, question=job.questions, answer=""))
                job.questions = ""
