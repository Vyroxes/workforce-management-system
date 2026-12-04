from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from app.database.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"))
    created_at = Column(DateTime, nullable=False)
    action = Column(String(100), nullable=False)
    details = Column(Text, nullable=False, default="")
