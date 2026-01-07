from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import get_db, Project, Track, TrackGroup
from app.models.schemas import (
    TrackGroupResponse, 
    TrackGroupCreate,
    TrackGroupUpdate, 
    AddTracksToGroup,
    GroupReorder, 
    TrackReorder,
    GroupingRequest,
    GroupingPreview,
    TrackResponse,
)
from app.services.grouper import apply_grouping_pattern, preview_grouping

router = APIRouter()


@router.get("", response_model=List[TrackGroupResponse])
async def list_groups(project_id: int, db: AsyncSession = Depends(get_db)):
    """List all groups in a project with their tracks."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get groups with tracks
    result = await db.execute(
        select(TrackGroup)
        .where(TrackGroup.project_id == project_id)
        .order_by(TrackGroup.position)
    )
    groups = result.scalars().all()
    
    response = []
    for group in groups:
        # Get tracks for this group
        tracks_result = await db.execute(
            select(Track)
            .where(Track.group_id == group.id)
            .order_by(Track.position_in_group)
        )
        tracks = tracks_result.scalars().all()
        
        response.append(TrackGroupResponse(
            id=group.id,
            project_id=group.project_id,
            name=group.name,
            matched_value=group.matched_value,
            position=group.position,
            tracks=[TrackResponse.model_validate(t) for t in tracks],
        ))
    
    return response


@router.post("", response_model=TrackGroupResponse)
async def create_group(
    project_id: int,
    group_data: TrackGroupCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new group manually with optional track IDs."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get max position
    result = await db.execute(
        select(TrackGroup.position)
        .where(TrackGroup.project_id == project_id)
        .order_by(TrackGroup.position.desc())
        .limit(1)
    )
    max_pos = result.scalar() or -1
    
    # Create group
    group = TrackGroup(
        project_id=project_id,
        name=group_data.name,
        matched_value=group_data.matched_value,
        position=max_pos + 1,
    )
    db.add(group)
    await db.flush()
    
    # Add tracks if provided
    tracks = []
    if group_data.track_ids:
        for position, track_id in enumerate(group_data.track_ids):
            result = await db.execute(
                select(Track).where(
                    Track.id == track_id,
                    Track.project_id == project_id
                )
            )
            track = result.scalar_one_or_none()
            if track:
                track.group_id = group.id
                track.position_in_group = position
                tracks.append(track)
    
    await db.flush()
    await db.refresh(group)
    
    return TrackGroupResponse(
        id=group.id,
        project_id=group.project_id,
        name=group.name,
        matched_value=group.matched_value,
        position=group.position,
        tracks=[TrackResponse.model_validate(t) for t in tracks],
    )


@router.post("/auto-single")
async def auto_group_single(
    project_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Create a separate group for each ungrouped track, using the display name as group name."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all ungrouped tracks
    result = await db.execute(
        select(Track)
        .where(Track.project_id == project_id, Track.group_id == None)
        .order_by(Track.display_name)
    )
    ungrouped_tracks = result.scalars().all()
    
    if not ungrouped_tracks:
        return {"message": "No ungrouped tracks found", "groups_created": 0}
    
    # Get max position
    result = await db.execute(
        select(TrackGroup.position)
        .where(TrackGroup.project_id == project_id)
        .order_by(TrackGroup.position.desc())
        .limit(1)
    )
    max_pos = result.scalar() or -1
    
    # Create a group for each track
    groups_created = 0
    for i, track in enumerate(ungrouped_tracks):
        group = TrackGroup(
            project_id=project_id,
            name=track.display_name,
            matched_value=None,
            position=max_pos + 1 + i,
        )
        db.add(group)
        await db.flush()
        
        track.group_id = group.id
        track.position_in_group = 0
        groups_created += 1
    
    await db.flush()
    
    return {"message": f"Created {groups_created} groups", "groups_created": groups_created}


@router.post("/preview", response_model=GroupingPreview)
async def preview_groups(
    project_id: int,
    request: GroupingRequest,
    db: AsyncSession = Depends(get_db),
):
    """Preview grouping without applying it."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all ungrouped tracks
    result = await db.execute(
        select(Track)
        .where(Track.project_id == project_id)
        .order_by(Track.original_filename)
    )
    tracks = result.scalars().all()
    
    return preview_grouping(tracks, request.pattern, project.name)


@router.post("/apply")
async def apply_groups(
    project_id: int,
    request: GroupingRequest,
    db: AsyncSession = Depends(get_db),
):
    """Apply grouping pattern to tracks."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all tracks
    result = await db.execute(
        select(Track)
        .where(Track.project_id == project_id)
        .order_by(Track.original_filename)
    )
    tracks = result.scalars().all()
    
    # Apply grouping
    await apply_grouping_pattern(db, project, tracks, request.pattern)
    
    # Update project's grouping pattern
    project.grouping_pattern = request.pattern
    await db.flush()
    
    return {"message": "Grouping applied successfully"}


@router.put("/{group_id}", response_model=TrackGroupResponse)
async def update_group(
    project_id: int,
    group_id: int,
    update: TrackGroupUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a group (rename, change position)."""
    result = await db.execute(
        select(TrackGroup).where(
            TrackGroup.id == group_id,
            TrackGroup.project_id == project_id
        )
    )
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    if update.name is not None:
        group.name = update.name
    if update.position is not None:
        group.position = update.position
    
    await db.flush()
    await db.refresh(group)
    
    # Get tracks
    tracks_result = await db.execute(
        select(Track)
        .where(Track.group_id == group.id)
        .order_by(Track.position_in_group)
    )
    tracks = tracks_result.scalars().all()
    
    return TrackGroupResponse(
        id=group.id,
        project_id=group.project_id,
        name=group.name,
        matched_value=group.matched_value,
        position=group.position,
        tracks=[TrackResponse.model_validate(t) for t in tracks],
    )


@router.put("/reorder", response_model=List[TrackGroupResponse])
async def reorder_groups(
    project_id: int,
    reorder: GroupReorder,
    db: AsyncSession = Depends(get_db),
):
    """Reorder groups by providing new order of group IDs."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Update positions
    for position, group_id in enumerate(reorder.group_ids):
        result = await db.execute(
            select(TrackGroup).where(
                TrackGroup.id == group_id,
                TrackGroup.project_id == project_id
            )
        )
        group = result.scalar_one_or_none()
        if group:
            group.position = position
    
    await db.flush()
    
    # Return updated list
    return await list_groups(project_id, db)


@router.put("/{group_id}/tracks/reorder")
async def reorder_tracks_in_group(
    project_id: int,
    group_id: int,
    reorder: TrackReorder,
    db: AsyncSession = Depends(get_db),
):
    """Reorder tracks within a group."""
    # Verify group exists
    result = await db.execute(
        select(TrackGroup).where(
            TrackGroup.id == group_id,
            TrackGroup.project_id == project_id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Update positions
    for position, track_id in enumerate(reorder.track_ids):
        result = await db.execute(
            select(Track).where(
                Track.id == track_id,
                Track.group_id == group_id
            )
        )
        track = result.scalar_one_or_none()
        if track:
            track.position_in_group = position
    
    await db.flush()
    
    return {"message": "Tracks reordered successfully"}


@router.post("/{group_id}/tracks")
async def add_tracks_to_group(
    project_id: int,
    group_id: int,
    data: AddTracksToGroup,
    db: AsyncSession = Depends(get_db),
):
    """Add tracks to an existing group."""
    # Verify group exists
    result = await db.execute(
        select(TrackGroup).where(
            TrackGroup.id == group_id,
            TrackGroup.project_id == project_id
        )
    )
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Get current max position in group
    result = await db.execute(
        select(Track.position_in_group)
        .where(Track.group_id == group_id)
        .order_by(Track.position_in_group.desc())
        .limit(1)
    )
    max_pos = result.scalar() or -1
    
    # Add tracks
    for i, track_id in enumerate(data.track_ids):
        result = await db.execute(
            select(Track).where(
                Track.id == track_id,
                Track.project_id == project_id
            )
        )
        track = result.scalar_one_or_none()
        if track:
            track.group_id = group_id
            track.position_in_group = max_pos + 1 + i
    
    await db.flush()
    return {"message": f"Added {len(data.track_ids)} tracks to group"}


@router.delete("/{group_id}/tracks/{track_id}")
async def remove_track_from_group(
    project_id: int,
    group_id: int,
    track_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Remove a track from a group (becomes ungrouped)."""
    result = await db.execute(
        select(Track).where(
            Track.id == track_id,
            Track.group_id == group_id,
            Track.project_id == project_id
        )
    )
    track = result.scalar_one_or_none()
    
    if not track:
        raise HTTPException(status_code=404, detail="Track not found in this group")
    
    track.group_id = None
    track.position_in_group = 0
    await db.flush()
    
    return {"message": "Track removed from group"}


@router.delete("/{group_id}")
async def delete_group(
    project_id: int,
    group_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a group (tracks become ungrouped)."""
    result = await db.execute(
        select(TrackGroup).where(
            TrackGroup.id == group_id,
            TrackGroup.project_id == project_id
        )
    )
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Ungroup tracks (set group_id to NULL)
    result = await db.execute(
        select(Track).where(Track.group_id == group_id)
    )
    tracks = result.scalars().all()
    for track in tracks:
        track.group_id = None
    
    await db.delete(group)
    return {"message": "Group deleted successfully"}

