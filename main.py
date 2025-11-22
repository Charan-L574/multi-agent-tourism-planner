from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import logging
import time
from typing import Dict, Any
from pathlib import Path

from models.request_models import TourismQueryRequest
from models.response_models import TourismQueryResponse
from agents.llm_orchestrator import LLMOrchestrator
from agents.weather_agent import WeatherAgent
from agents.places_agent_enhanced import EnhancedPlacesAgent
from utils.nominatim import NominatimGeocoder

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Global agents (initialized at startup)
llm_orchestrator = None
weather_agent = None
places_agent = None
geocoder = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize agents on startup"""
    global llm_orchestrator, weather_agent, places_agent, geocoder
    
    logger.info("🚀 Initializing Multi-Agent Tourism Planning System...")
    
    # Initialize LLM Orchestrator (Parent Agent) with HuggingFace API
    try:
        api_key = os.getenv("HUGGINGFACE_API_KEY")
        if not api_key:
            logger.error("⚠️  HUGGINGFACE_API_KEY not found in environment variables")
            logger.info("📝 Create a .env file with: HUGGINGFACE_API_KEY=your_token_here")
            logger.info("🔗 Get your token from: https://huggingface.co/settings/tokens")
            raise ValueError("Missing HUGGINGFACE_API_KEY")
        
        llm_orchestrator = LLMOrchestrator(api_key=api_key, model_name="google/flan-t5-base")
    except Exception as e:
        logger.error(f"❌ Failed to initialize LLM Orchestrator: {e}")
        raise
    
    # Initialize Child Agents
    weather_agent = WeatherAgent()
    places_agent = EnhancedPlacesAgent()
    geocoder = NominatimGeocoder()
    
    logger.info("✅ All agents initialized successfully!")
    logger.info("📍 System ready to accept requests at /tourism/query")
    logger.info(f"🔗 API Documentation: http://localhost:8000/docs")
    
    yield
    
    # Cleanup
    logger.info("🛑 Shutting down agents...")


app = FastAPI(
    title="Multi-Agent Tourism Planning System",
    description="AI-powered tourism assistant using LLM orchestration and real-time APIs. "
                "Built for AI Internship Assessment - Inkle",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests with timing"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {process_time:.2f}s")
    return response


@app.get("/", response_class=FileResponse, tags=["Web Interface"])
async def root():
    """Serve the web interface"""
    index_path = Path(__file__).parent / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    else:
        # Fallback to JSON if HTML not found
        return JSONResponse(content={
            "status": "operational",
            "system": "Multi-Agent Tourism Planning System",
            "version": "2.0.0",
        "description": "AI-powered tourism assistant for Inkle AI Internship Assessment",
        "architecture": {
            "parent_agent": {
                "name": "LLM Orchestrator",
                "technology": "HuggingFace Inference API (FLAN-T5-base)",
                "capabilities": ["City extraction", "Intent detection", "Agent routing"]
            },
            "child_agents": [
                {
                    "name": "Weather Agent",
                    "api": "Open-Meteo",
                    "provides": "Real-time weather data"
                },
                {
                    "name": "Places Agent",
                    "api": "Overpass (OpenStreetMap)",
                    "provides": "Tourist attractions"
                }
            ],
            "utilities": [
                {
                    "name": "Geocoder",
                    "api": "Nominatim",
                    "provides": "City to coordinates conversion"
                }
            ]
        },
        "features": [
            "Zero local model storage",
            "Response caching (5min TTL)",
            "Real-time API data only",
            "Structured JSON responses",
            "Multi-agent orchestration"
        ],
        "endpoints": {
            "query": "/tourism/query",
            "health": "/health",
            "stats": "/stats",
            "docs": "/docs"
            }
        })


@app.get("/api/info", tags=["System"])
async def api_info():
    """API information endpoint (for programmatic access)"""
    return {
        "status": "operational",
        "system": "Multi-Agent Tourism Planning System",
        "version": "2.0.0",
        "description": "AI-powered tourism assistant for Inkle AI Internship Assessment",
        "architecture": {
            "parent_agent": {
                "name": "LLM Orchestrator",
                "technology": "HuggingFace Inference API (FLAN-T5-base)",
                "capabilities": ["City extraction", "Intent detection", "Agent routing"]
            },
            "child_agents": [
                {
                    "name": "Weather Agent",
                    "api": "Open-Meteo",
                    "provides": "Real-time weather data"
                },
                {
                    "name": "Places Agent",
                    "api": "Overpass (OpenStreetMap)",
                    "provides": "Tourist attractions"
                }
            ],
            "utilities": [
                {
                    "name": "Geocoder",
                    "api": "Nominatim",
                    "provides": "City to coordinates conversion"
                }
            ]
        },
        "features": [
            "Zero local model storage",
            "Response caching (5min TTL)",
            "Real-time API data only",
            "Structured JSON responses",
            "Multi-agent orchestration"
        ],
        "endpoints": {
            "web_interface": "/",
            "query": "/tourism/query",
            "health": "/health",
            "stats": "/stats",
            "docs": "/docs"
        }
    }


@app.post("/tourism/query", response_model=TourismQueryResponse, tags=["Tourism"])
async def tourism_query(request: TourismQueryRequest):
    """
    Main endpoint for tourism queries.
    
    **Multi-Agent Workflow:**
    1. **Parent LLM Agent** analyzes query → extracts city + intent
    2. **Geocoder** converts city name → coordinates
    3. **Child Agents** (Weather/Places) called based on intent
    4. **Response Aggregator** combines results → structured JSON
    
    **Example Request:**
    ```json
    {
        "input": "I'm going to Paris, show me weather and attractions"
    }
    ```
    
    **Example Response:**
    ```json
    {
        "message": "In Paris it's currently 18°C with a 20% chance of rain.\\nAnd these are the places you can go:\\n• Eiffel Tower\\n• Louvre Museum",
        "city": "Paris",
        "coordinates": {"latitude": 48.8566, "longitude": 2.3522},
        "weather": {"temperature": 18.0, "precipitation_probability": 20, "description": "..."},
        "places": [{"name": "Eiffel Tower", "type": "attraction"}]
    }
    ```
    """
    start_time = time.time()
    
    try:
        # STEP 1: LLM Orchestrator analyzes the query (handles state/country resolution)
        logger.info(f"🤖 Parent Agent (LLM): Analyzing query: '{request.input}'")
        intent_analysis = llm_orchestrator.analyze_query(request.input)
        
        if not intent_analysis:
            logger.warning("Failed to extract intent from query")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Could not understand the query",
                    "message": "Please specify a city name clearly. Example: 'Weather in London'",
                    "suggestions": [
                        "Include a city name in your query",
                        "Use phrases like 'in [city]' or 'going to [city]'",
                        "Be specific about what you want (weather/places/both)"
                    ]
                }
            )
        
        logger.info(f"✅ Intent Analysis: city={intent_analysis.city}, weather={intent_analysis.weather}, places={intent_analysis.places}")
        
        # STEP 2: Geocode the city
        logger.info(f"🌍 Geocoding: {intent_analysis.city}")
        coordinates = geocoder.geocode_city(intent_analysis.city)
        
        if not coordinates:
            logger.warning(f"City not found: {intent_analysis.city}")
            return TourismQueryResponse(
                message=f"I don't know if this place exists. Please specify a city name (not a state or country).",
                city=intent_analysis.city,
                error="City not found in geocoding database"
            )
        
        logger.info(f"✅ Coordinates: {coordinates.latitude:.4f}, {coordinates.longitude:.4f}")
        
        # STEP 3: Call child agents based on intent
        weather_info = None
        places_list = None
        response_parts = []
        
        # Call Weather Agent if needed
        if intent_analysis.weather:
            logger.info(f"🌦️  Child Agent (Weather): Fetching weather data...")
            weather_info = weather_agent.get_weather(intent_analysis.city, coordinates)
            
            if weather_info:
                response_parts.append(weather_info.description)
                logger.info(f"✅ Weather: {weather_info.temperature}°C")
            else:
                response_parts.append(f"Weather data not available for {intent_analysis.city}.")
                logger.warning("Weather agent returned no data")
        
        # Call Places Agent if needed
        if intent_analysis.places:
            logger.info(f"🏞️  Child Agent (Places): Fetching tourist attractions...")
            places_list = places_agent.get_places(intent_analysis.city, coordinates)
            
            if places_list and len(places_list) > 0:
                # Format with line-by-line bullet points as per assignment examples
                if weather_info:
                    # Combined with weather
                    places_text = "And these are the places you can go:\n" + "\n".join(
                        [f"    • {place.name}" for place in places_list]
                    )
                else:
                    # Places only
                    places_text = f"In {intent_analysis.city} these are the places you can go,\n" + "\n".join(
                        [f"    • {place.name}" for place in places_list]
                    )
                
                response_parts.append(places_text)
                logger.info(f"✅ Found {len(places_list)} attractions")
            elif places_list is not None:
                response_parts.append(f"No major tourist attractions found near {intent_analysis.city}. Please try a specific city name (e.g., if you meant Karnataka, try Bangalore or Mysore).")
                logger.warning("No tourist attractions found")
            else:
                response_parts.append(f"Places data not available for {intent_analysis.city}.")
                logger.warning("Places agent returned no data")
        
        # STEP 4: Aggregate results
        final_message = "\n".join(response_parts) if response_parts else f"Information about {intent_analysis.city} is not available."
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Query completed in {elapsed_time:.2f}s")
        
        return TourismQueryResponse(
            message=final_message,
            city=intent_analysis.city,
            coordinates=coordinates,
            weather=weather_info,
            places=places_list
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal server error",
                "message": "An unexpected error occurred while processing your request",
                "type": type(e).__name__
            }
        )


@app.get("/health", tags=["System"])
async def health():
    """Detailed health check with agent status"""
    agents_status = {
        "llm_orchestrator": llm_orchestrator is not None,
        "weather_agent": weather_agent is not None,
        "places_agent": places_agent is not None,
        "geocoder": geocoder is not None
    }
    
    all_healthy = all(agents_status.values())
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "agents": agents_status,
        "timestamp": time.time()
    }


@app.get("/stats", tags=["System"])
async def stats():
    """System statistics and performance metrics"""
    cache_stats = llm_orchestrator.get_cache_stats() if llm_orchestrator else {}
    
    return {
        "system": "Multi-Agent Tourism Planning System",
        "version": "2.0.0",
        "llm_cache": cache_stats,
        "agents_initialized": {
            "llm_orchestrator": llm_orchestrator is not None,
            "weather_agent": weather_agent is not None,
            "places_agent": places_agent is not None,
            "geocoder": geocoder is not None
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
