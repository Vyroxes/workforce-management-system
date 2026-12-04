from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer
from app.database.database import Base


class ScheduleEntry(Base):
    __tablename__ = "schedule_entries"
    __table_args__ = (CheckConstraint("ends_at > starts_at"),)
    id = Column(Integer, primary_key=True)
    employee_id = Column(ForeignKey("employees.id"), nullable=False, index=True)
    starts_at = Column(DateTime, nullable=False)
    ends_at = Column(DateTime, nullable=False)
    deleted_at = Column(DateTime)
