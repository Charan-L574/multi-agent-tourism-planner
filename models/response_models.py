from pydantic import BaseModel
from typing import Optional, List


class Coordinates(BaseModel):
    """Geographical coordinates"""
    latitude: float
    longitude: float


class IntentAnalysis(BaseModel):
    """LLM-extracted intent and entities"""
    city: str
    weather: bool
    places: bool


class WeatherInfo(BaseModel):
    """Weather information from Open-Meteo"""
    temperature: float
    precipitation_probability: Optional[float] = None
    description: str


class Place(BaseModel):
    """Tourist attraction"""
    name: str
    type: Optional[str] = None


class TourismQueryResponse(BaseModel):
    """Complete response for tourism query"""
    message: str
    city: Optional[str] = None
    coordinates: Optional[Coordinates] = None
    weather: Optional[WeatherInfo] = None
    places: Optional[List[Place]] = None
    error: Optional[str] = None
