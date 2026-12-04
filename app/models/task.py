from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text
from app.database.database import Base


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("estimated_minutes > 0"),
        CheckConstraint("status IN ('TODO', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')"),
        CheckConstraint("priority IN ('LOW', 'MEDIUM', 'HIGH')"),
    )
    id = Column(Integer, primary_key=True)
    position_id = Column(ForeignKey("positions.id"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    description = Column(Text, nullable=False, default="")
    estimated_minutes = Column(Integer, nullable=False)
    deadline = Column(DateTime, nullable=False)
    priority = Column(String(10), nullable=False)
    status = Column(String(20), nullable=False, default="TODO")
    assigned_employee_id = Column(ForeignKey("employees.id"))
    created_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime)
