"""
Regex-based grouping service for audio tracks.
Groups tracks based on pattern matching in filenames.
"""

import re
from typing import List, Dict, Tuple
from collections import defaultdict

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Track, TrackGroup, Project
from app.models.schemas import GroupingPreview


def extract_groups_from_tracks(
    tracks: List[Track], 
    pattern: str
) -> Tuple[Dict[str, List[Track]], List[Track]]:
    """
    Extract groups from tracks based on regex pattern.
    
    Args:
        tracks: List of Track objects
        pattern: Regex pattern with at least one capture group
        
    Returns:
        Tuple of (groups dict, unmatched tracks list)
    """
    groups: Dict[str, List[Track]] = defaultdict(list)
    unmatched: List[Track] = []
    
    try:
        regex = re.compile(pattern)
    except re.error as e:
        raise ValueError(f"Invalid regex pattern: {e}")
    
    for track in tracks:
        match = regex.search(track.original_filename)
        if match:
            # Use the first capture group as the key
            if match.groups():
                key = match.group(1)
            else:
                # If no capture group, use full match
                key = match.group(0)
            groups[key].append(track)
        else:
            unmatched.append(track)
    
    return dict(groups), unmatched


def natural_sort_key(s: str) -> List:
    """Natural sort key for strings containing numbers."""
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r'(\d+)', s)
    ]


def preview_grouping(tracks: List[Track], pattern: str, project_name: str = "") -> GroupingPreview:
    """
    Preview grouping without applying it.
    
    Returns a GroupingPreview with group info and unmatched tracks.
    
    Args:
        tracks: List of Track objects
        pattern: Regex pattern with at least one capture group
        project_name: Name of the project to use in group names
    """
    groups, unmatched = extract_groups_from_tracks(tracks, pattern)
    
    # Sort groups by key naturally
    sorted_keys = sorted(groups.keys(), key=natural_sort_key)
    
    group_previews = []
    for key in sorted_keys:
        group_tracks = groups[key]
        # Sort tracks within group by filename
        sorted_tracks = sorted(group_tracks, key=lambda t: natural_sort_key(t.original_filename))
        
        # Build group name: "ProjectName - MatchedValue" or just "Gruppe MatchedValue" as fallback
        if project_name:
            group_name = f"{project_name} - {key}"
        else:
            group_name = f"Gruppe {key}"
        
        group_previews.append({
            "name": group_name,
            "matched_value": key,
            "track_count": len(sorted_tracks),
            "tracks": [
                {"id": t.id, "filename": t.original_filename}
                for t in sorted_tracks
            ],
        })
    
    unmatched_previews = [
        {"id": t.id, "filename": t.original_filename}
        for t in sorted(unmatched, key=lambda t: natural_sort_key(t.original_filename))
    ]
    
    return GroupingPreview(
        groups=group_previews,
        unmatched_count=len(unmatched),
        unmatched_tracks=unmatched_previews,
    )


async def apply_grouping_pattern(
    db: AsyncSession,
    project: Project,
    tracks: List[Track],
    pattern: str,
) -> None:
    """
    Apply grouping pattern to tracks, creating TrackGroup entries.
    
    This will:
    1. Delete all existing groups for the project
    2. Create new groups based on the pattern
    3. Assign tracks to groups
    """
    # Delete existing groups
    await db.execute(
        delete(TrackGroup).where(TrackGroup.project_id == project.id)
    )
    
    # Reset all track group assignments
    for track in tracks:
        track.group_id = None
        track.position_in_group = 0
    
    # Extract groups
    groups, unmatched = extract_groups_from_tracks(tracks, pattern)
    
    # Sort groups by key naturally
    sorted_keys = sorted(groups.keys(), key=natural_sort_key)
    
    # Create groups and assign tracks
    for position, key in enumerate(sorted_keys):
        group_tracks = groups[key]
        
        # Build group name: "ProjectName - MatchedValue"
        if project.name:
            group_name = f"{project.name} - {key}"
        else:
            group_name = f"Gruppe {key}"
        
        # Create group
        group = TrackGroup(
            project_id=project.id,
            name=group_name,
            matched_value=key,
            position=position,
        )
        db.add(group)
        await db.flush()
        
        # Assign tracks to group, sorted by filename
        sorted_tracks = sorted(group_tracks, key=lambda t: natural_sort_key(t.original_filename))
        for track_pos, track in enumerate(sorted_tracks):
            track.group_id = group.id
            track.position_in_group = track_pos
    
    await db.flush()

