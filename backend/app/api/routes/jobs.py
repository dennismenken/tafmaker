import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import get_db, Job, Project
from app.models.schemas import JobResponse, CreateTafRequest, TafStatusResponse
from app.services.job_runner import start_taf_job

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/app/data")


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: int, db: AsyncSession = Depends(get_db)):
    """Get job status and progress."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse.model_validate(job)


@router.get("/projects/{project_id}/taf-status", response_model=TafStatusResponse)
async def get_taf_status(project_id: int, db: AsyncSession = Depends(get_db)):
    """Check if a TAF file exists for this project."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Find the last successful TAF job with existing output file
    result = await db.execute(
        select(Job)
        .where(
            Job.project_id == project_id,
            Job.type == "taf",
            Job.status == "completed"
        )
        .order_by(Job.completed_at.desc())
        .limit(1)
    )
    job = result.scalar_one_or_none()
    
    if job and job.output_file and os.path.exists(job.output_file):
        file_size = os.path.getsize(job.output_file)
        return TafStatusResponse(
            available=True,
            job_id=job.id,
            filename=os.path.basename(job.output_file),
            file_size=file_size,
            created_at=job.completed_at,
        )
    
    return TafStatusResponse(available=False)


@router.post("/projects/{project_id}/create-taf", response_model=JobResponse)
async def create_taf(
    project_id: int,
    request: CreateTafRequest,
    db: AsyncSession = Depends(get_db),
):
    """Start TAF creation job."""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Create job record
    job = Job(
        project_id=project_id,
        type="taf",
        status="pending",
        progress=0,
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)
    
    # Start background job
    output_name = request.output_name or project.name
    start_taf_job(job.id, project_id, output_name)
    
    return JobResponse.model_validate(job)


@router.get("/{job_id}/download")
async def download_output(job_id: int, db: AsyncSession = Depends(get_db)):
    """Download the output file from a completed job."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Job not completed")
    
    if not job.output_file or not os.path.exists(job.output_file):
        raise HTTPException(status_code=404, detail="Output file not found")
    
    filename = os.path.basename(job.output_file)
    return FileResponse(
        job.output_file,
        media_type="application/octet-stream",
        filename=filename,
    )

