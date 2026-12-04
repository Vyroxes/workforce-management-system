from sqlalchemy import Column, ForeignKey, Integer, String
from app.database.database import Base


class RememberedSession(Base):
    __tablename__ = 'remembered_sessions'
    token_hash = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey('users.id'), nullable=False)
    password_version = Column(Integer, nullable=False)
