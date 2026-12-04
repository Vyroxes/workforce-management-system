from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String, text
from app.database.database import Base


class WorkTimeEntry(Base):
    __tablename__ = "work_time_entries"
    __table_args__ = (
        CheckConstraint("finished_at IS NULL OR finished_at >= started_at"),
        Index("one_active_work_session", "employee_id", unique=True,
              sqlite_where=text("finished_at IS NULL")),
    )
    id = Column(Integer, primary_key=True)
    employee_id = Column(ForeignKey("employees.id"), nullable=False, index=True)
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime)
    modified_by = Column(ForeignKey("users.id"))
    correction_note = Column(String(500))
