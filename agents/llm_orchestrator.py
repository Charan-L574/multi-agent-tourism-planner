import requests
import re
import os
import json
import logging
from typing import Optional, Dict, Any
from cachetools import TTLCache
from models.response_models import IntentAnalysis
from utils.location_mapping import resolve_location

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMOrchestrator:
    """
    Parent Agent: Advanced LLM orchestrator using HuggingFace API.
    
    Responsibilities:
    - Extract city name from user input using structured prompts
    - Detect intent (weather, places, or both) with high accuracy
    - Route requests to appropriate child agents
    - Cache responses for efficiency
    """
    
    def __init__(self, api_key: str = None, model_name: str = "google/flan-t5-base"):
        """
        Initialize the LLM orchestrator using HuggingFace API.
        
        Args:
            api_key: HuggingFace API token (or set HUGGINGFACE_API_KEY env var)
            model_name: HuggingFace model identifier (default: flan-t5-base)
        """
        self.api_key = api_key or os.getenv("HUGGINGFACE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "HuggingFace API key required. Set HUGGINGFACE_API_KEY environment variable "
                "or pass api_key parameter. Get your key from: https://huggingface.co/settings/tokens"
            )
        
        self.model_name = model_name
        self.api_url = f"https://api-inference.huggingface.co/models/{model_name}"
        self.headers = {"Authorization": f"Bearer {self.api_key}"}
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # Cache for LLM responses (5 minute TTL)
        self.cache = TTLCache(maxsize=100, ttl=300)
        
        logger.info(f"✅ LLM Orchestrator initialized with HuggingFace API ({model_name})")
        logger.info(f"📦 Response caching enabled (TTL: 5 minutes)")
    
    def _generate_response(self, prompt: str, max_length: int = 64, use_cache: bool = True) -> str:
        """
        Generate response from LLM using HuggingFace Inference API with caching.
        
        Args:
            prompt: Input prompt
            max_length: Maximum length of generated text
            use_cache: Whether to use cached responses
            
        Returns:
            Generated text
        """
        # Check cache
        cache_key = f"{prompt}_{max_length}"
        if use_cache and cache_key in self.cache:
            logger.debug("Cache hit for prompt")
            return self.cache[cache_key]
        
        try:
            payload = {
                "inputs": prompt,
                "parameters": {
                    "max_length": max_length,
                    "temperature": 0.3,  # Lower for more consistent results
                    "do_sample": False,
                    "return_full_text": False
                },
                "options": {
                    "wait_for_model": True,
                    "use_cache": True
                }
            }
            
            response = self.session.post(
                self.api_url,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Handle different response formats
            generated_text = ""
            if isinstance(result, list) and len(result) > 0:
                generated_text = result[0].get("generated_text", "").strip()
            elif isinstance(result, dict):
                generated_text = result.get("generated_text", "").strip()
            
            # Cache the result
            if use_cache and generated_text:
                self.cache[cache_key] = generated_text
            
            return generated_text
            
        except requests.RequestException as e:
            logger.error(f"HuggingFace API error: {e}")
            return ""
        except Exception as e:
            logger.error(f"Unexpected error in LLM generation: {e}")
            return ""
    
    def extract_city(self, user_input: str) -> Optional[str]:
        """
        Extract city name from user input using hybrid approach.
        
        Args:
            user_input: Natural language query
            
        Returns:
            City name if found, None otherwise
        """
        # Check if input is just a city name (no other words)
        trimmed = user_input.strip()
        words = trimmed.split()
        
        # If 1-2 words and looks like a city name, accept it directly
        if 1 <= len(words) <= 2:
            # Check if it's alphabetic and reasonable length
            if all(word.isalpha() for word in words) and 3 <= len(trimmed) <= 50:
                city = ' '.join(word.capitalize() for word in words)
                logger.info(f"Extracted city (bare city name): {city}")
                return city
        
        # Try regex patterns for queries with context
        patterns = [
            # Explicit location phrases
            r'(?:in|to|at|visit|visiting|going to|traveling to|travel to|plan in|itinerary for|trip to)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)',
            # City followed by action keywords
            r'([A-Za-z]+(?:\s+[A-Za-z]+)?)\s+(?:weather|places|tourism|attractions|tourist|plan|itinerary|trip)',
            # Tell/show me about city
            r'(?:tell|show).*?(?:about|me)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)',
            # City at start
            r'^([A-Za-z]+(?:\s+[A-Za-z]+)?)\s+(?:weather|places|attractions)',
            # "about City"
            r'(?:about)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)',
            # "need/want" phrases with "in City"
            r'(?:need|want).*?(?:in|for)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)',
            # More aggressive: Any capitalized word near location keywords (2+ chars)
            r'(?:city|place|location|destination).*?([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, user_input, re.IGNORECASE)
            if match:
                city = match.group(1).strip()
                # Capitalize first letter of each word
                city = ' '.join(word.capitalize() for word in city.split())
                # Filter out common words that aren't cities
                if 2 <= len(city) <= 50 and city.lower() not in ['day', 'days', 'plan', 'trip', 'the', 'and', 'need', 'want']:
                    logger.info(f"Extracted city via regex: {city}")
                    return city
        
        # Fallback to LLM if regex fails
        logger.info(f"Regex failed, trying LLM for: {user_input}")
        
        prompt = f"""Extract the city name from this text. Return ONLY the city name.

Examples:
"I need a 5 day plan in Bangalore" -> Bangalore
"Weather in Paris" -> Paris
"Going to New York" -> New York
"Tokyo places" -> Tokyo
"Tell me about London" -> London

Text: "{user_input}"

City:"""
        
        city = self._generate_response(prompt, max_length=32).strip()
        
        # Clean up the response
        city = re.sub(r'[^\w\s-]', '', city)
        city = city.strip()
        
        # Try to extract first capitalized word if LLM returned sentence
        if city:
            # Look for capitalized words
            cap_match = re.search(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b', city)
            if cap_match:
                city = cap_match.group(1)
        
        # Validate
        if city and 2 <= len(city) <= 50:
            # Check if it's actually English letters
            if re.match(r'^[A-Za-z\s-]+$', city):
                logger.info(f"Extracted city via LLM: {city}")
                return city
        
        logger.warning(f"Failed to extract city from: {user_input}")
        return None
    
    def detect_intent(self, user_input: str) -> Dict[str, bool]:
        """
        Detect user intent with high accuracy using hybrid approach.
        
        Args:
            user_input: Natural language query
            
        Returns:
            Dictionary with 'weather' and 'places' boolean flags
        """
        # Enhanced prompt for better intent detection
        prompt = f"""Task: Classify user query intent.

Categories:
- weather: Asks about temperature, climate, rain, forecast
- places: Asks about attractions, tourism, things to do, visit
- both: Asks about weather AND places

Examples:
"Weather in Paris" -> weather
"Places to visit in Tokyo" -> places
"Tell me about London" -> both
"I'm going to Rome, what should I see and what's the weather?" -> both

Query: "{user_input}"

Answer (weather/places/both):"""
        
        intent_response = self._generate_response(prompt, max_length=16).strip().lower()
        
        # Keyword-based detection (primary for reliability)
        user_lower = user_input.lower()
        weather_keywords = ['weather', 'temperature', 'temp', 'rain', 'climate', 'forecast', 'hot', 'cold', 'sunny']
        places_keywords = ['place', 'places', 'attraction', 'tourist', 'visit', 'see', 'go', 'things to do', 'sightseeing', 'landmark', 'plan', 'itinerary', 'trip', 'day plan', 'tour']
        
        has_weather_keyword = any(kw in user_lower for kw in weather_keywords)
        has_places_keyword = any(kw in user_lower for kw in places_keywords)
        
        # LLM-based detection (secondary)
        llm_says_weather = 'weather' in intent_response or 'both' in intent_response
        llm_says_places = 'place' in intent_response or 'both' in intent_response or 'attraction' in intent_response
        
        # Combine both signals
        wants_weather = has_weather_keyword or llm_says_weather
        wants_places = has_places_keyword or llm_says_places
        
        # Check if user just provided a bare city name (no keywords at all)
        word_count = len(user_input.strip().split())
        
        # Default to both if completely ambiguous OR if just city name provided
        if not wants_weather and not wants_places:
            wants_weather = True
            wants_places = True
            if word_count <= 2:
                logger.info("Bare city name detected, providing both weather and places")
            else:
                logger.info("Intent ambiguous, defaulting to both weather and places")
        
        return {
            'weather': wants_weather,
            'places': wants_places
        }
    
    def analyze_query(self, user_input: str) -> Optional[IntentAnalysis]:
        """
        Complete analysis: extract city and detect intent.
        
        Args:
            user_input: Natural language query
            
        Returns:
            IntentAnalysis object if successful, None otherwise
        """
        try:
            logger.info(f"🔍 Analyzing query: '{user_input}'")
            logger.info(f"📏 Query length: {len(user_input)} chars")
            
            # Extract city
            city = self.extract_city(user_input)
            if not city:
                logger.error(f"❌ Failed to extract city from: '{user_input}'")
                logger.error(f"💡 Suggestion: Try 'I'm going to Bangalore' or 'Places in Bangalore'")
                return None
            
            logger.info(f"Extracted location: {city}")
            
            # Resolve state/country to city
            resolved_city, resolution_msg = resolve_location(city)
            if resolution_msg:
                logger.info(f"🗺️  {resolution_msg}")
                city = resolved_city
            
            # Detect intent
            intent = self.detect_intent(user_input)
            logger.info(f"Detected intent - Weather: {intent['weather']}, Places: {intent['places']}")
            
            return IntentAnalysis(
                city=city,
                weather=intent['weather'],
                places=intent['places']
            )
            
        except Exception as e:
            logger.error(f"Error in LLM orchestrator: {e}", exc_info=True)
            return None
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics for monitoring."""
        return {
            "cache_size": len(self.cache),
            "cache_max_size": self.cache.maxsize,
            "cache_ttl_seconds": 300
        }
