from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from ...database import Job,Session

def export_jobs(path):
    workbook=Workbook();sheet=workbook.active;sheet.title="Jobs";sheet.append(["ID","Role","Company","Email","Cover Letter","Stage","Job Status","Job Description","Application Questions and Answers","Draft Versions","Latest Draft"])
    with Session() as session:
        jobs=session.scalars(select(Job).options(selectinload(Job.drafts),selectinload(Job.application_questions)).order_by(Job.id))
        for job in jobs:
            latest=max(job.drafts,key=lambda item:item.version).content if job.drafts else ""
            qa="\n\n".join(f"Q{i}: {item.question}\nA: {item.answer}" for i,item in enumerate(job.application_questions,1))
            sheet.append([job.id,job.role,job.company,job.email,job.cover_letter,job.stage,job.job_status,job.description,qa,len(job.drafts),latest])
    workbook.save(path)
