from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class IncidentBase(BaseModel):
    start_date: datetime
    end_date: Optional[datetime] = None
    description: Optional[str] = None

class IncidentCreate(IncidentBase):
    forklift_id: int

class IncidentUpdate(IncidentBase):
    pass

class IncidentResponse(IncidentBase):
    id: int
    forklift_id: int
    downtime_minutes: Optional[int] = None

    class Config:
        from_attributes = True

class ForkliftBase(BaseModel):
    brand: str
    number: str
    capacity: Decimal = Field(decimal_places=3)
    is_active: bool = True
    edited_by: Optional[str] = None

class ForkliftCreate(ForkliftBase):
    pass

class ForkliftUpdate(ForkliftBase):
    pass

class ForkliftResponse(ForkliftBase):
    id: int
    updated_at: datetime
    incidents: List[IncidentResponse] = []

    class Config:
        from_attributes = True
