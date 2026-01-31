from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class Runner(BaseModel):
    id: str
    name: str
    number: int
    draw: int
    jockey: str
    trainer: str
    form: str
    official_rating: int
    rpr: Optional[int] = None
    ts: Optional[int] = None
    odds: float
    days_since_run: Optional[int] = None

class Race(BaseModel):
    id: str
    venue: str
    time: datetime
    name: str
    distance: str
    going: str
    class_rating: int
    surface: str
    runners: List[Runner]
