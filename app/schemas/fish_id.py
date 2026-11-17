from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class WaterRegulationCard(BaseModel):
    jurisdiction: str = Field(..., description="Jurisdiction title (e.g. Local Water, Federal Water)")
    size_limit: str = Field(..., description="Main size limit display value (e.g. 24\", 14\" Minimum)")
    size_limit_subtitle: str = Field("Minimum Size", description="Subtitle label below size limit (e.g. Minimum Size, Slot Limit)")
    measurement_type: str = Field("FORK LENGTH", description="Measurement type in upper case (e.g. FORK LENGTH, TOTAL LENGTH)")
    measurement_subtitle: str = Field("How To Measure", description="Subtitle label for measurement card (How To Measure)")
    how_to_measure: str = Field("Tip Of Snout → Fork Of Tail", description="Instruction description (e.g. Tip Of Snout → Fork Of Tail)")
    bag_limit: str = Field(..., description="Daily limit per person (e.g. 3 Fish)")
    bag_limit_subtitle: str = Field("Per Person", description="Subtitle label for bag limit (Per Person)")
    vessel_limit: str = Field(..., description="Limit per vessel (e.g. 6 Fish or —)")
    vessel_limit_subtitle: str = Field("Per Vessel", description="Subtitle label for vessel limit (Per Vessel)")
    aggregate_limit: str = Field("—", description="Aggregate limit value (e.g. 5 Fish or —)")
    season: str = Field("Open", description="Season status badge (Open, Closed, Restricted)")
    season_subtitle: str = Field("Seasons Vary By Region", description="Subtitle label for season card")
    season_duration: str = Field("All Year", description="Season duration details (e.g. All Year, May 1 - Oct 31)")
    edibility: str = Field("Excellent", description="Edibility rating (Excellent, Good, Fair, Poor/Inedible)")
    is_restricted: bool = Field(False, description="Whether harvest is restricted or special permit required")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "jurisdiction": "Local Water",
                "size_limit": "24\"",
                "size_limit_subtitle": "Minimum Size",
                "measurement_type": "FORK LENGTH",
                "measurement_subtitle": "How To Measure",
                "how_to_measure": "Tip Of Snout → Fork Of Tail",
                "bag_limit": "3 Fish",
                "bag_limit_subtitle": "Per Person",
                "vessel_limit": "6 Fish",
                "vessel_limit_subtitle": "Per Vessel",
                "aggregate_limit": "5 Fish",
                "season": "Open",
                "season_subtitle": "Seasons Vary By Region",
                "season_duration": "All Year",
                "edibility": "Excellent",
                "is_restricted": False
            }
        }
    )


class RegulationRuleResponse(BaseModel):
    jurisdiction: str = Field(..., description="Jurisdiction title (e.g. Florida State Waters, US Federal Waters)")
    size_limit: str = Field(..., description="Size limit rule (e.g. 24\" Minimum Length)")
    measurement_type: str = Field("Fork Length", description="Measurement type: Fork Length or Total Length")
    bag_limit: str = Field(..., description="Daily bag limit per person (e.g. 3 Fish)")
    vessel_limit: str = Field(..., description="Daily vessel limit per boat (e.g. 6 Fish)")
    aggregate_limit: str = Field(..., description="Aggregate limit across species (e.g. 5 Fish)")
    season: str = Field(..., description="Open season status (e.g. Open All Year)")
    is_restricted: Optional[bool] = Field(False, description="Whether species is restricted")


class FishScanResponse(BaseModel):
    id: str = Field(..., description="Unique scan history ID")
    user_id: str = Field(..., description="User ID")
    image_url: str = Field(..., description="AWS S3 image URL of the scanned fish photo")
    species_name: str = Field(..., description="Identified fish common name (e.g. Largemouth Bass)")
    scientific_name: str = Field(..., description="Identified scientific name (e.g. Ocyurus Chrysurus / Micropterus salmoides)")
    confidence_score: float = Field(..., description="AI confidence score (0.0 to 1.0, e.g. 0.96)")
    confidence_display: str = Field("96%", description="Formatted percentage for UI Match Confidence badge (e.g. 96%)")
    edibility: str = Field("Excellent", description="Edibility rating (Excellent, Good, Fair, Poor/Inedible)")
    description: Optional[str] = Field(None, description="Species summary description")
    
    # UI Tabs: Local Water vs Federal Water
    local_water: WaterRegulationCard = Field(..., description="Local Water / State regulation card matching UI")
    federal_water: WaterRegulationCard = Field(..., description="Federal Water regulation card matching UI")

    # Backward-compatible fields
    state_rules: RegulationRuleResponse = Field(..., description="State rules data card")
    federal_rules: RegulationRuleResponse = Field(..., description="Federal rules data card")
    disclaimer: str = Field(
        "Regulations Displayed Are For Guidance Only. Always Check The Latest Local And Federal Rules Before Fishing.",
        description="Official bottom card disclaimer text",
    )
    scanned_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a8d3de21292e1b6601ff8c5",
                "user_id": "6a8c0643f0d0c6f5e9839d07",
                "image_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/fish_scans/bass.jpg",
                "species_name": "Largemouth Bass",
                "scientific_name": "Ocyurus Chrysurus",
                "confidence_score": 0.96,
                "confidence_display": "96%",
                "edibility": "Excellent",
                "description": "Popular North American game fish.",
                "local_water": {
                    "jurisdiction": "Local Water",
                    "size_limit": "24\"",
                    "size_limit_subtitle": "Minimum Size",
                    "measurement_type": "FORK LENGTH",
                    "measurement_subtitle": "How To Measure",
                    "how_to_measure": "Tip Of Snout → Fork Of Tail",
                    "bag_limit": "3 Fish",
                    "bag_limit_subtitle": "Per Person",
                    "vessel_limit": "6 Fish",
                    "vessel_limit_subtitle": "Per Vessel",
                    "aggregate_limit": "5 Fish",
                    "season": "Open",
                    "season_subtitle": "Seasons Vary By Region",
                    "season_duration": "All Year",
                    "edibility": "Excellent",
                    "is_restricted": False
                },
                "federal_water": {
                    "jurisdiction": "Federal Water",
                    "size_limit": "24\"",
                    "size_limit_subtitle": "Minimum Size",
                    "measurement_type": "FORK LENGTH",
                    "measurement_subtitle": "How To Measure",
                    "how_to_measure": "Measure From Tip Of Snout → Fork Of Tail",
                    "bag_limit": "3 Fish",
                    "bag_limit_subtitle": "Per Person",
                    "vessel_limit": "6 Fish",
                    "vessel_limit_subtitle": "Per Vessel",
                    "aggregate_limit": "—",
                    "season": "Open",
                    "season_subtitle": "Seasons Vary By Region",
                    "season_duration": "All Year",
                    "edibility": "Excellent",
                    "is_restricted": False
                },
                "state_rules": {
                    "jurisdiction": "Florida State Waters",
                    "size_limit": "24\" Minimum Length",
                    "measurement_type": "Fork Length",
                    "bag_limit": "3 Fish",
                    "vessel_limit": "6 Fish",
                    "aggregate_limit": "5 Fish",
                    "season": "Open All Year"
                },
                "federal_rules": {
                    "jurisdiction": "US Federal Waters",
                    "size_limit": "24\" Minimum Length",
                    "measurement_type": "Total Length",
                    "bag_limit": "3 Fish",
                    "vessel_limit": "6 Fish",
                    "aggregate_limit": "None",
                    "season": "Open"
                },
                "disclaimer": "Regulations Displayed Are For Guidance Only. Always Check The Latest Local And Federal Rules Before Fishing.",
                "scanned_at": "2026-08-25T13:00:00Z"
            }
        }
    )


class FishScanSummaryItem(BaseModel):
    id: str = Field(..., description="Unique scan history ID")
    image_url: str = Field(..., description="AWS S3 photo URL")
    species_name: str = Field(..., description="Identified fish common name")
    scientific_name: Optional[str] = Field(None, description="Scientific name")
    confidence_display: Optional[str] = Field("98%", description="Formatted match percentage badge")
    edibility: Optional[str] = Field("Excellent", description="Edibility rating")
    is_restricted: bool = Field(False, description="True if restricted in either local or federal waters")
    is_restricted_local: bool = Field(False, description="True if restricted in local state waters")
    is_restricted_federal: bool = Field(False, description="True if restricted in federal waters")
    scanned_at: Optional[datetime] = Field(None, description="Scan timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a92524c3110772566dce5b6",
                "image_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/fish_scans/blue_shark.jpg",
                "species_name": "Blue Shark",
                "scientific_name": "Prionace glauca",
                "confidence_display": "98%",
                "edibility": "Poor/Inedible",
                "is_restricted": False,
                "is_restricted_local": False,
                "is_restricted_federal": False,
                "scanned_at": "2026-08-29T03:30:20Z"
            }
        }
    )


class FishScanHistoryListResponse(BaseModel):
    items: List[FishScanSummaryItem] = Field(default_factory=list, description="Paginated lightweight scan history list")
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
    confidence_display: Optional[str] = Field("96%", description="Match confidence")
    local_water: Optional[WaterRegulationCard] = Field(None, description="Local water card")
    federal_water: Optional[WaterRegulationCard] = Field(None, description="Federal water card")
    state_rules: RegulationRuleResponse = Field(..., description="State rules")
    federal_rules: RegulationRuleResponse = Field(..., description="Federal rules")


class RegulationSearchListResponse(BaseModel):
    items: List[RegulationSearchItemResponse] = Field(default_factory=list, description="Paginated regulations list")
    total: int = Field(0, description="Total matching species count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more regulations exist")
