import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import get_db, Project, Track
from app.models.schemas import TrackResponse, TrackReorder

router = APIRouter()

# Supported audio formats
SUPPORTED_FORMATS = {".mp3", ".ogg", ".opus", ".wav", ".m4a", ".aiff", ".flac", ".aac", ".m4b", ".mp4"}
DATA_DIR = os.environ.get("DATA_DIR", "/app/data")


@router.get("", response_model=List[TrackResponse])
async def list_tracks(project_id: int, db: AsyncSession = Depends(get_db)):
    """List all tracks in a project."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    result = await db.execute(
        select(Track)
        .where(Track.project_id == project_id)
        .order_by(Track.group_id, Track.position_in_group)
    )
    tracks = result.scalars().all()
    return [TrackResponse.model_validate(t) for t in tracks]


@router.post("", response_model=List[TrackResponse])
async def upload_tracks(
    project_id: int,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload multiple audio tracks to a project."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Create upload directory for this project
    upload_dir = f"{DATA_DIR}/uploads/{project_id}"
    os.makedirs(upload_dir, exist_ok=True)
    
    # Get current max position
    result = await db.execute(
        select(Track.position_in_group)
        .where(Track.project_id == project_id, Track.group_id.is_(None))
        .order_by(Track.position_in_group.desc())
        .limit(1)
    )
    max_pos = result.scalar() or -1
    
    uploaded_tracks = []
    
    for i, file in enumerate(files):
        # Validate file extension
        filename = file.filename or f"track_{uuid.uuid4()}"
        _, ext = os.path.splitext(filename)
        
        if ext.lower() not in SUPPORTED_FORMATS:
            continue  # Skip unsupported files
        
        # Generate unique filename
        unique_filename = f"{uuid.uuid4()}{ext}"
        file_path = f"{upload_dir}/{unique_filename}"
        
        # Save file
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Create track record
        display_name = os.path.splitext(filename)[0]
        track = Track(
            project_id=project_id,
            original_filename=filename,
            display_name=display_name,
            position_in_group=max_pos + 1 + i,
            file_path=file_path,
        )
        db.add(track)
        uploaded_tracks.append(track)
    
    await db.flush()
    
    # Refresh all tracks to get IDs
    for track in uploaded_tracks:
        await db.refresh(track)
    
    return [TrackResponse.model_validate(t) for t in uploaded_tracks]


@router.delete("/{track_id}")
async def delete_track(project_id: int, track_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a track."""
    result = await db.execute(
        select(Track).where(Track.id == track_id, Track.project_id == project_id)
    )
    track = result.scalar_one_or_none()
    
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    
    # Delete file
    if os.path.exists(track.file_path):
        os.remove(track.file_path)
    
    await db.delete(track)
    return {"message": "Track deleted successfully"}


@router.put("/{track_id}/rename")
async def rename_track(
    project_id: int, 
    track_id: int, 
    display_name: str,
    db: AsyncSession = Depends(get_db)
):
    """Rename a track's display name."""
    result = await db.execute(
        select(Track).where(Track.id == track_id, Track.project_id == project_id)
    )
    track = result.scalar_one_or_none()
    
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    
    track.display_name = display_name
    await db.flush()
    await db.refresh(track)
    
    return TrackResponse.model_validate(track)

