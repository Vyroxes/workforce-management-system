from sqlalchemy import Boolean, Column, DateTime, Integer, String
from app.database.database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    login = Column(String(80), unique=True, nullable=False)
    password_hash = Column(String(300), nullable=False)
    role = Column(String(20), nullable=False, default="EMPLOYEE")
    is_active = Column(Boolean, nullable=False, default=True)
    must_change_password = Column(Boolean, nullable=False, default=True)
    password_version = Column(Integer, nullable=False, default=1)
    last_login = Column(DateTime)
    failed_attempts = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime)
