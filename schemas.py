from pydantic import BaseModel, Field
from typing import Literal, Optional


class ReportCreate(BaseModel):
    category: Optional[str] = Field(default=None, max_length=60)
    text: Optional[str] = Field(default=None, max_length=1000)
    injuries: Optional[bool] = None
    weapon: Optional[bool] = None
    in_danger: Optional[bool] = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    location_source: Optional[Literal["device", "typed"]] = None