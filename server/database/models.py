from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database.config import Base


class EmployeeDetection(Base):
    __tablename__ = "employee_detections"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    yolo_track_id = Column(Integer, index=True)
    first_seen = Column(DateTime, default=datetime.now)
    source = Column(String, default="Main")
