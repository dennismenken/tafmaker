"""
Background job runner for audio processing tasks.
Uses threading for simplicity - suitable for homelab use.
"""

import os
import threading
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import create_engine

from app.models.entities import Job, Track, TrackGroup, Project

# Sync engine for background threads
DATA_DIR = os.environ.get("DATA_DIR", "/app/data")
DATABASE_URL = f"sqlite:///{DATA_DIR}/tafmaker.db"
sync_engine = create_engine(DATABASE_URL, echo=False)


def get_sync_session():
    """Get a synchronous database session for background jobs."""
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(bind=sync_engine)
    return SessionLocal()


def update_job_progress(
    session: Session,
    job_id: int,
    progress: int,
    message: Optional[str] = None,
    status: Optional[str] = None,
):
    """Update job progress in database."""
    job = session.query(Job).filter(Job.id == job_id).first()
    if job:
        job.progress = progress
        if message:
            job.progress_message = message
        if status:
            job.status = status
        session.commit()


def complete_job(
    session: Session,
    job_id: int,
    output_file: Optional[str] = None,
    error: Optional[str] = None,
):
    """Mark job as completed or failed."""
    job = session.query(Job).filter(Job.id == job_id).first()
    if job:
        job.completed_at = datetime.utcnow()
        if error:
            job.status = "failed"
            job.error_message = error
        else:
            job.status = "completed"
            job.output_file = output_file
            job.progress = 100
        session.commit()


def run_taf_creation(job_id: int, project_id: int, output_name: str):
    """
    Background task to create TAF file.
    This runs in a separate thread.
    """
    session = get_sync_session()
    
    try:
        # Update job status
        update_job_progress(session, job_id, 0, "Starting TAF creation...", "running")
        
        # Get project and groups
        project = session.query(Project).filter(Project.id == project_id).first()
        if not project:
            complete_job(session, job_id, error="Project not found")
            return
        
        groups = (
            session.query(TrackGroup)
            .filter(TrackGroup.project_id == project_id)
            .order_by(TrackGroup.position)
            .all()
        )
        
        if not groups:
            # If no groups, get all tracks directly
            tracks = (
                session.query(Track)
                .filter(Track.project_id == project_id)
                .order_by(Track.position_in_group)
                .all()
            )
            if not tracks:
                complete_job(session, job_id, error="No tracks found")
                return
            
            # Create single list of track files
            input_files = [track.file_path for track in tracks]
            chapter_names = [track.display_name for track in tracks]
        else:
            # Merge tracks per group first, then create TAF
            input_files = []
            chapter_names = []
            
            from app.services.audio import merge_tracks_to_opus
            
            total_groups = len(groups)
            for i, group in enumerate(groups):
                progress = int((i / total_groups) * 80)
                update_job_progress(
                    session, job_id, progress, 
                    f"Processing group {i+1}/{total_groups}: {group.name}"
                )
                
                # Get tracks for this group
                tracks = (
                    session.query(Track)
                    .filter(Track.group_id == group.id)
                    .order_by(Track.position_in_group)
                    .all()
                )
                
                if tracks:
                    track_files = [t.file_path for t in tracks]
                    # Merge group tracks to single opus file
                    merged_file = merge_tracks_to_opus(track_files, project_id, group.id)
                    input_files.append(merged_file)
                    chapter_names.append(group.name)
        
        if not input_files:
            complete_job(session, job_id, error="No audio files to process")
            return
        
        # Create TAF
        update_job_progress(session, job_id, 85, "Creating TAF file...")
        
        from app.services.audio import create_taf_file
        
        output_dir = f"{DATA_DIR}/output"
        os.makedirs(output_dir, exist_ok=True)
        
        # Sanitize output name
        safe_name = "".join(c for c in output_name if c.isalnum() or c in " -_").strip()
        output_file = f"{output_dir}/{safe_name}.taf"
        
        create_taf_file(output_file, input_files, chapter_names)
        
        update_job_progress(session, job_id, 100, "TAF creation complete!")
        complete_job(session, job_id, output_file=output_file)
        
    except Exception as e:
        complete_job(session, job_id, error=str(e))
    finally:
        session.close()


def start_taf_job(job_id: int, project_id: int, output_name: str):
    """Start TAF creation in background thread."""
    thread = threading.Thread(
        target=run_taf_creation,
        args=(job_id, project_id, output_name),
        daemon=True,
    )
    thread.start()

