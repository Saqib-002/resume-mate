from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class EmailDraft(Base):
    __tablename__ = "email_drafts"
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    job_role: Mapped[str] = mapped_column(String(300), default="")
    job_company: Mapped[str] = mapped_column(String(300), default="")
    recipient: Mapped[str] = mapped_column(String(500))
    subject: Mapped[str] = mapped_column(String(1000))
    body_html: Mapped[str] = mapped_column(Text)
    resume_path: Mapped[str] = mapped_column(Text, default="")
    gmail_draft_id: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(30), default="Local draft")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    job: Mapped["Job"] = relationship()
