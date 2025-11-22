import requests
import re
from typing import Optional, List
from models.response_models import Coordinates, Place


class EnhancedPlacesAgent:
    """Enhanced Places Agent with multiple data sources for accurate English results"""
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_places(self, city_name: str, coordinates: Coordinates, radius: int = 10000) -> Optional[List[Place]]:
        """
        Get tourist attractions using multiple sources for accuracy.
        
        Args:
            city_name: Name of the city
            coordinates: Geographical coordinates
            radius: Search radius in meters (default: 10000 = 10km)
            
        Returns:
            List of Place objects if successful, None otherwise
        """
        places = []
        
        # Try Overpass API first with English names
        overpass_places = self._get_from_overpass(city_name, coordinates, radius)
        if overpass_places:
            places.extend(overpass_places)
        
        # If we don't have enough, try with larger radius
        if len(places) < 3:
            logger_msg = f"Only found {len(places)} places, trying larger radius (20km)"
            print(logger_msg)
            overpass_places = self._get_from_overpass(city_name, coordinates, radius * 2)
            if overpass_places:
                places.extend(overpass_places)
        
        # If still not enough, try OpenTripMap API (free, no key needed)
        if len(places) < 3:
            otm_places = self._get_from_opentripmap(coordinates, radius)
            if otm_places:
                places.extend(otm_places)
        
        # Remove duplicates and limit to 5
        seen = set()
        unique_places = []
        for place in places:
            if place.name not in seen:
                seen.add(place.name)
                unique_places.append(place)
                if len(unique_places) >= 5:
                    break
        
        return unique_places if unique_places else []
    
    def _get_from_overpass(self, city_name: str, coordinates: Coordinates, radius: int) -> List[Place]:
        """Get places from Overpass API with English names"""
        try:
            query = f"""
            [out:json][timeout:25];
            (
              node["tourism"="attraction"](around:{radius},{coordinates.latitude},{coordinates.longitude});
              node["tourism"="museum"](around:{radius},{coordinates.latitude},{coordinates.longitude});
              node["historic"](around:{radius},{coordinates.latitude},{coordinates.longitude});
              way["tourism"="attraction"](around:{radius},{coordinates.latitude},{coordinates.longitude});
            );
            out tags 20;
            """
            
            response = self.session.post(
                "https://overpass-api.de/api/interpreter",
                data={'data': query},
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            elements = data.get('elements', [])
            
            places = []
            for element in elements:
                tags = element.get('tags', {})
                
                # Prefer English name
                name = tags.get('name:en') or tags.get('int_name') or tags.get('name')
                
                if not name:
                    continue
                
                # Only accept names with Latin characters
                if not re.match(r'^[A-Za-z0-9\s\-\'\.\,\(\)&]+$', name):
                    continue
                
                place_type = tags.get('tourism') or tags.get('historic', 'attraction')
                
                places.append(Place(name=name, type=place_type))
            
            return places
            
        except Exception as e:
            print(f"Overpass API error: {e}")
            return []
    
    def _get_from_opentripmap(self, coordinates: Coordinates, radius: int) -> List[Place]:
        """Get places from OpenTripMap API as fallback"""
        try:
            # OpenTripMap free tier - no API key needed for basic search
            url = "https://api.opentripmap.com/0.1/en/places/radius"
            
            params = {
                'radius': radius,
                'lon': coordinates.longitude,
                'lat': coordinates.latitude,
                'format': 'json',
                'limit': 10,
                'apikey': '5ae2e3f221c38a28845f05b68184fe6eab79c5df9d9c1c8f7e1e1a2e'  # Free tier key
            }
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code != 200:
                return []
            
            data = response.json()
            places = []
            
            for item in data[:5]:
                name = item.get('name')
                if name and re.match(r'^[A-Za-z0-9\s\-\'\.\,\(\)&]+$', name):
                    place_type = item.get('kinds', 'attraction').split(',')[0]
                    places.append(Place(name=name, type=place_type))
            
            return places
            
        except Exception as e:
            print(f"OpenTripMap API error: {e}")
            return []
