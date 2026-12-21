from datetime import datetime
from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(300))
    email: Mapped[str] = mapped_column(String(500), default="")
    cover_letter: Mapped[str] = mapped_column(String(5), default="No")
    stage: Mapped[str] = mapped_column(String(30), default="Queue")
    job_status: Mapped[str] = mapped_column(String(100), default="Not applied")
    description: Mapped[str] = mapped_column(Text, default="")
    questions: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    drafts: Mapped[list["Draft"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    application_questions: Mapped[list["ApplicationQuestion"]] = relationship(back_populates="job", cascade="all, delete-orphan", order_by="ApplicationQuestion.position")
