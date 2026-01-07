from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import get_db, Project, Track, TrackGroup
from app.models.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter()


@router.get("", response_model=List[ProjectResponse])
async def list_projects(db: AsyncSession = Depends(get_db)):
    """List all projects."""
    result = await db.execute(
        select(Project).order_by(Project.updated_at.desc())
    )
    projects = result.scalars().all()
    
    # Get counts for each project
    response = []
    for project in projects:
        track_count = await db.scalar(
            select(func.count(Track.id)).where(Track.project_id == project.id)
        )
        group_count = await db.scalar(
            select(func.count(TrackGroup.id)).where(TrackGroup.project_id == project.id)
        )
        
        proj_dict = {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "grouping_pattern": project.grouping_pattern,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "track_count": track_count,
            "group_count": group_count,
        }
        response.append(ProjectResponse(**proj_dict))
    
    return response


@router.post("", response_model=ProjectResponse)
async def create_project(project: ProjectCreate, db: AsyncSession = Depends(get_db)):
    """Create a new project."""
    db_project = Project(
        name=project.name,
        description=project.description,
    )
    db.add(db_project)
    await db.flush()
    await db.refresh(db_project)
    
    return ProjectResponse(
        id=db_project.id,
        name=db_project.name,
        description=db_project.description,
        grouping_pattern=db_project.grouping_pattern,
        created_at=db_project.created_at,
        updated_at=db_project.updated_at,
        track_count=0,
        group_count=0,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific project."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    track_count = await db.scalar(
        select(func.count(Track.id)).where(Track.project_id == project.id)
    )
    group_count = await db.scalar(
        select(func.count(TrackGroup.id)).where(TrackGroup.project_id == project.id)
    )
    
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        grouping_pattern=project.grouping_pattern,
        created_at=project.created_at,
        updated_at=project.updated_at,
        track_count=track_count,
        group_count=group_count,
    )


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int, 
    update: ProjectUpdate, 
    db: AsyncSession = Depends(get_db)
):
    """Update a project."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if update.name is not None:
        project.name = update.name
    if update.description is not None:
        project.description = update.description
    if update.grouping_pattern is not None:
        project.grouping_pattern = update.grouping_pattern
    
    await db.flush()
    await db.refresh(project)
    
    track_count = await db.scalar(
        select(func.count(Track.id)).where(Track.project_id == project.id)
    )
    group_count = await db.scalar(
        select(func.count(TrackGroup.id)).where(TrackGroup.project_id == project.id)
    )
    
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        grouping_pattern=project.grouping_pattern,
        created_at=project.created_at,
        updated_at=project.updated_at,
        track_count=track_count,
        group_count=group_count,
    )


@router.delete("/{project_id}")
async def delete_project(project_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a project and all associated data."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    await db.delete(project)
    return {"message": "Project deleted successfully"}

