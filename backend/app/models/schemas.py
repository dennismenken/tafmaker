from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


# ============ Project Schemas ============

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    grouping_pattern: Optional[str] = None


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    grouping_pattern: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    track_count: Optional[int] = None
    group_count: Optional[int] = None


# ============ Track Schemas ============

class TrackBase(BaseModel):
    original_filename: str
    display_name: str


class TrackResponse(TrackBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    project_id: int
    group_id: Optional[int] = None
    position_in_group: int
    duration_ms: Optional[int] = None
    file_path: str
    created_at: datetime


class TrackReorder(BaseModel):
    track_ids: List[int]


# ============ TrackGroup Schemas ============

class TrackGroupBase(BaseModel):
    name: str


class TrackGroupCreate(TrackGroupBase):
    matched_value: Optional[str] = None
    track_ids: Optional[List[int]] = None


class AddTracksToGroup(BaseModel):
    track_ids: List[int]


class TrackGroupUpdate(BaseModel):
    name: Optional[str] = None
    position: Optional[int] = None


class TrackGroupResponse(TrackGroupBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    project_id: int
    matched_value: Optional[str] = None
    position: int
    tracks: List[TrackResponse] = []


class GroupReorder(BaseModel):
    group_ids: List[int]


# ============ Grouping Schemas ============

class GroupingRequest(BaseModel):
    pattern: str


class GroupingPreview(BaseModel):
    groups: List[dict]  # {name, matched_value, track_count, tracks: [{id, filename}]}
    unmatched_count: int
    unmatched_tracks: List[dict]


# ============ Job Schemas ============

class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    project_id: int
    type: str
    status: str
    progress: int
    progress_message: Optional[str] = None
    output_file: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class CreateTafRequest(BaseModel):
    output_name: Optional[str] = None


class TafStatusResponse(BaseModel):
    available: bool
    job_id: Optional[int] = None
    filename: Optional[str] = None
    file_size: Optional[int] = None
    created_at: Optional[datetime] = None

