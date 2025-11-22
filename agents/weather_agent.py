import requests
from typing import Optional
from models.response_models import Coordinates, WeatherInfo


class WeatherAgent:
    """Child Agent: Retrieves weather information from Open-Meteo API"""
    
    BASE_URL = "https://api.open-meteo.com/v1/forecast"
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_weather(self, city_name: str, coordinates: Coordinates) -> Optional[WeatherInfo]:
        """
        Get current weather information for given coordinates.
        
        Args:
            city_name: Name of the city (for error messages)
            coordinates: Geographical coordinates
            
        Returns:
            WeatherInfo object if successful, None otherwise
        """
        try:
            params = {
                'latitude': coordinates.latitude,
                'longitude': coordinates.longitude,
                'current_weather': 'true',
                'hourly': 'precipitation_probability'
            }
            
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Extract current weather
            current = data.get('current_weather', {})
            temperature = current.get('temperature')
            
            if temperature is None:
                return None
            
            # Extract precipitation probability (first hour)
            hourly = data.get('hourly', {})
            precip_probs = hourly.get('precipitation_probability', [])
            precip_prob = precip_probs[0] if precip_probs else None
            
            # Create description
            if precip_prob is not None:
                description = f"In {city_name} it's currently {temperature}°C with a {precip_prob}% chance of rain."
            else:
                description = f"In {city_name} it's currently {temperature}°C."
            
            return WeatherInfo(
                temperature=temperature,
                precipitation_probability=precip_prob,
                description=description
            )
            
        except requests.RequestException as e:
            print(f"Open-Meteo API error: {e}")
            return None
        except (KeyError, ValueError, IndexError) as e:
            print(f"Error parsing weather data: {e}")
            return None
