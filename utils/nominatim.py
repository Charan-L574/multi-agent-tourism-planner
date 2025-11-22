import requests
from typing import Optional, Dict
from models.response_models import Coordinates


class NominatimGeocoder:
    """Geocoding utility using OpenStreetMap Nominatim API"""
    
    BASE_URL = "https://nominatim.openstreetmap.org/search"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'TourismPlanningSystem/1.0'
        })
    
    def geocode_city(self, city_name: str) -> Optional[Coordinates]:
        """
        Convert city name to geographical coordinates.
        
        Args:
            city_name: Name of the city to geocode
            
        Returns:
            Coordinates object if found, None otherwise
        """
        try:
            params = {
                'q': city_name,
                'format': 'json',
                'limit': 1
            }
            
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            results = response.json()
            
            if not results:
                return None
            
            location = results[0]
            return Coordinates(
                latitude=float(location['lat']),
                longitude=float(location['lon'])
            )
            
        except requests.RequestException as e:
            print(f"Nominatim API error: {e}")
            return None
        except (KeyError, ValueError, IndexError) as e:
            print(f"Error parsing Nominatim response: {e}")
            return None
