from sqlalchemy import Column, Date, ForeignKey, Integer, String
from app.database.database import Base


class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    birth_date = Column(Date, nullable=False)
    email = Column(String(254), nullable=False)
    phone = Column(String(40), nullable=False)
    hire_date = Column(Date, nullable=False)
    position_id = Column(ForeignKey("positions.id"), nullable=False)
    department_id = Column(ForeignKey("departments.id"), nullable=False)
