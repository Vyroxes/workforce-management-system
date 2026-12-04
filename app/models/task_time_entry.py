from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, text
from app.database.database import Base


class TaskTimeEntry(Base):
    __tablename__ = "task_time_entries"
    __table_args__ = (
        CheckConstraint("finished_at IS NULL OR finished_at >= started_at"),
        Index("one_active_task_employee", "employee_id", unique=True,
              sqlite_where=text("finished_at IS NULL")),
        Index("one_active_task_session", "task_id", unique=True,
              sqlite_where=text("finished_at IS NULL")),
    )
    id = Column(Integer, primary_key=True)
    task_id = Column(ForeignKey("tasks.id"), nullable=False, index=True)
    employee_id = Column(ForeignKey("employees.id"), nullable=False, index=True)
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime)
