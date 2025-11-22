from pydantic import BaseModel, Field


class TourismQueryRequest(BaseModel):
    """Request model for tourism query endpoint"""
    input: str = Field(..., description="Natural language query about tourism", min_length=1)
    
    class Config:
        json_schema_extra = {
            "example": {
                "input": "I'm going to Bangalore, tell me weather and places"
            }
        }
