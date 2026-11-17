from datetime import datetime, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class RegulationRuleModel(BaseModel):
    jurisdiction: str = Field(..., description="Jurisdiction label (e.g. Florida State Waters, US Federal Waters)")
    size_limit: str = Field(..., description="Size limit rule (e.g. 14 in Minimum Length)")
    measurement_type: str = Field("Fork Length", description="Measurement method: Fork Length or Total Length")
    bag_limit: str = Field(..., description="Daily limit per person (e.g. 5 Fish)")
    vessel_limit: str = Field(..., description="Daily limit per vessel (e.g. 10 Fish)")
    aggregate_limit: str = Field(..., description="Aggregate limit across species (e.g. 5 Fish)")
    season: str = Field(..., description="Season status: Open All Year, Open Apr-Nov, Closed")


class FishScanHistoryModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID of the owner")
    image_url: str = Field(..., description="AWS S3 URL of the scanned fish photo")
    species_name: str = Field(..., description="Identified fish species common name (e.g. Largemouth Bass)")
    scientific_name: str = Field(..., description="Identified species scientific name (e.g. Micropterus salmoides)")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="AI identification confidence score (0.0 to 1.0)")
    edibility: str = Field("Excellent", description="Fish edibility rating: Excellent, Good, Fair, Do Not Eat")
    description: Optional[str] = Field(default=None, description="Overview species description")
    state_rules: RegulationRuleModel = Field(..., description="State level regulation rules")
    federal_rules: RegulationRuleModel = Field(..., description="Federal level regulation rules")
    scanned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class USFishRegulationModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    species_name: str = Field(..., description="Fish species common name")
    scientific_name: str = Field(..., description="Scientific name")
    state: str = Field(..., description="US State code or name (e.g. Florida, FL)")
    edibility: str = Field("Excellent", description="Edibility rating")
    description: str = Field(..., description="Species summary")
    state_rules: RegulationRuleModel = Field(..., description="State rules")
    federal_rules: RegulationRuleModel = Field(..., description="Federal rules")
