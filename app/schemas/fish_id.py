from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class RegulationRuleResponse(BaseModel):
    jurisdiction: str = Field(..., description="Jurisdiction title (e.g. Florida State Waters, US Federal Waters)")
    size_limit: str = Field(..., description="Size limit rule (e.g. 14 in Minimum Length)")
    measurement_type: str = Field("Fork Length", description="Measurement type: Fork Length or Total Length")
    bag_limit: str = Field(..., description="Daily bag limit per person (e.g. 5 Fish)")
    vessel_limit: str = Field(..., description="Daily vessel limit per boat (e.g. 10 Fish)")
    aggregate_limit: str = Field(..., description="Aggregate limit across species (e.g. 5 Fish)")
    season: str = Field(..., description="Open season status (e.g. Open All Year)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "jurisdiction": "Florida State Waters",
                "size_limit": "14 in Minimum Length",
                "measurement_type": "Fork Length",
                "bag_limit": "5 Fish",
                "vessel_limit": "10 Fish",
                "aggregate_limit": "5 Fish",
                "season": "Open All Year"
            }
        }
    )


class FishScanResponse(BaseModel):
    id: str = Field(..., description="Unique scan history ID")
    user_id: str = Field(..., description="User ID")
    image_url: str = Field(..., description="S3 image URL of the scanned fish photo")
    species_name: str = Field(..., description="Identified fish common name (e.g. Largemouth Bass)")
    scientific_name: str = Field(..., description="Identified scientific name (e.g. Micropterus salmoides)")
    confidence_score: float = Field(..., description="AI confidence score (0.0 to 1.0)")
    edibility: str = Field(..., description="Edibility rating (Excellent, Good, Fair, Do Not Eat)")
    description: Optional[str] = Field(None, description="Species summary description")
    state_rules: RegulationRuleResponse = Field(..., description="State rules data card")
    federal_rules: RegulationRuleResponse = Field(..., description="Federal rules data card")
    scanned_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f11",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "image_url": "https://s3.amazonaws.com/fish_scans/bass.jpg",
                "species_name": "Largemouth Bass",
                "scientific_name": "Micropterus salmoides",
                "confidence_score": 0.98,
                "edibility": "Excellent",
                "description": "Popular freshwater game fish native to North America.",
                "state_rules": {
                    "jurisdiction": "Florida State Waters",
                    "size_limit": "14 in Minimum Length",
                    "measurement_type": "Fork Length",
                    "bag_limit": "5 Fish",
                    "vessel_limit": "10 Fish",
                    "aggregate_limit": "5 Fish",
                    "season": "Open All Year"
                },
                "federal_rules": {
                    "jurisdiction": "US Federal Waters",
                    "size_limit": "14 in Minimum Length",
                    "measurement_type": "Total Length",
                    "bag_limit": "5 Fish",
                    "vessel_limit": "10 Fish",
                    "aggregate_limit": "None",
                    "season": "Open"
                },
                "scanned_at": "2026-08-06T09:00:00Z"
            }
        }
    )


class FishScanHistoryListResponse(BaseModel):
    items: List[FishScanResponse] = Field(default_factory=list, description="Paginated user scan history list")
    total: int = Field(0, description="Total scans count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more scans exist")


class RegulationSearchItemResponse(BaseModel):
    species_name: str = Field(..., description="Fish common name")
    scientific_name: str = Field(..., description="Scientific name")
    state: Optional[str] = Field("Florida", description="US State")
    edibility: str = Field(..., description="Edibility rating")
    description: str = Field(..., description="Species summary")
    state_rules: RegulationRuleResponse = Field(..., description="State rules")
    federal_rules: RegulationRuleResponse = Field(..., description="Federal rules")


class RegulationSearchListResponse(BaseModel):
    items: List[RegulationSearchItemResponse] = Field(default_factory=list, description="Paginated regulations list")
    total: int = Field(0, description="Total matching species count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more regulations exist")
