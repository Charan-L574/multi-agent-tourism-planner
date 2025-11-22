"""
Location mapping utility to handle states, countries, and their major cities.
"""

# Mapping of states/regions to their major tourist cities
STATE_TO_CITY = {
    # India
    'karnataka': 'bangalore',
    'maharashtra': 'mumbai',
    'tamil nadu': 'chennai',
    'rajasthan': 'jaipur',
    'uttar pradesh': 'agra',
    'kerala': 'kochi',
    'goa': 'panaji',
    'west bengal': 'kolkata',
    'delhi': 'new delhi',
    'punjab': 'amritsar',
    'gujarat': 'ahmedabad',
    'andhra pradesh': 'hyderabad',
    'telangana': 'hyderabad',
    'madhya pradesh': 'bhopal',
    'bihar': 'patna',
    'odisha': 'bhubaneswar',
    'assam': 'guwahati',
    
    # USA
    'california': 'los angeles',
    'new york': 'new york city',
    'texas': 'houston',
    'florida': 'miami',
    'illinois': 'chicago',
    'nevada': 'las vegas',
    'washington': 'seattle',
    'massachusetts': 'boston',
    'arizona': 'phoenix',
    'colorado': 'denver',
    
    # UK
    'england': 'london',
    'scotland': 'edinburgh',
    'wales': 'cardiff',
    
    # Other
    'bavaria': 'munich',
    'catalonia': 'barcelona',
    'tuscany': 'florence',
}

# Mapping of countries to their capital/major tourist cities
COUNTRY_TO_CITY = {
    # Major countries
    'india': 'new delhi',
    'usa': 'new york city',
    'united states': 'new york city',
    'uk': 'london',
    'united kingdom': 'london',
    'france': 'paris',
    'germany': 'berlin',
    'italy': 'rome',
    'spain': 'madrid',
    'japan': 'tokyo',
    'china': 'beijing',
    'south korea': 'seoul',
    'australia': 'sydney',
    'canada': 'toronto',
    'brazil': 'rio de janeiro',
    'mexico': 'mexico city',
    'russia': 'moscow',
    'turkey': 'istanbul',
    'egypt': 'cairo',
    'thailand': 'bangkok',
    'singapore': 'singapore',
    'malaysia': 'kuala lumpur',
    'indonesia': 'jakarta',
    'vietnam': 'hanoi',
    'philippines': 'manila',
    'uae': 'dubai',
    'saudi arabia': 'riyadh',
    'south africa': 'cape town',
    'argentina': 'buenos aires',
    'netherlands': 'amsterdam',
    'belgium': 'brussels',
    'switzerland': 'zurich',
    'austria': 'vienna',
    'sweden': 'stockholm',
    'norway': 'oslo',
    'denmark': 'copenhagen',
    'finland': 'helsinki',
    'poland': 'warsaw',
    'czech republic': 'prague',
    'greece': 'athens',
    'portugal': 'lisbon',
    'ireland': 'dublin',
    'new zealand': 'auckland',
}


def resolve_location(location: str):
    """
    Resolve state or country names to major cities.
    
    Args:
        location: Location name (city, state, or country)
        
    Returns:
        Tuple of (resolved_city, message) where message explains what happened
    """
    location_lower = location.lower().strip()
    
    # Check if it's a state
    if location_lower in STATE_TO_CITY:
        resolved = STATE_TO_CITY[location_lower].title()
        return resolved, f"Showing results for {resolved}, a major city in {location.title()}"
    
    # Check if it's a country
    if location_lower in COUNTRY_TO_CITY:
        resolved = COUNTRY_TO_CITY[location_lower].title()
        return resolved, f"Showing results for {resolved}, the capital/major city of {location.title()}"
    
    # Not a state or country, return as-is
    return location, ""
