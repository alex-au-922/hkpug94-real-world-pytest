from datetime import date
from typing import Optional

from pydantic import BaseModel

# --- NASA API Schemas ---


class DiameterUnit(BaseModel):
    estimated_diameter_min: float
    estimated_diameter_max: float


class DiameterData(BaseModel):
    # NASA returns multiple units (miles, feet), we only care about KM
    kilometers: DiameterUnit


class Asteroid(BaseModel):
    id: str
    name: str
    is_potentially_hazardous_asteroid: bool
    estimated_diameter: DiameterData


class NasaFeedResponse(BaseModel):
    element_count: int
    near_earth_objects: dict[date, list[Asteroid]]


# --- Pentagon API Schemas ---


class NtfyResponse(BaseModel):
    id: str
    time: int
    topic: str
    message: Optional[str] = None
