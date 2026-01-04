from pydantic import BaseModel, Field


class CacheKey(BaseModel):
    api_key: str = Field(..., description="API key for authentication")
