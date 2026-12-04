from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, String
from app.database.database import Base


class Absence(Base):
    __tablename__ = "absences"
    __table_args__ = (CheckConstraint("date_to >= date_from"),)
    id = Column(Integer, primary_key=True)
    employee_id = Column(ForeignKey("employees.id"), nullable=False, index=True)
    type = Column(String(20), nullable=False)
    date_from = Column(Date, nullable=False)
    date_to = Column(Date, nullable=False)
    note = Column(String(500), nullable=False, default="")
    deleted_at = Column(DateTime)
