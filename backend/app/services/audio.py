"""
Audio processing service for TAFmaker.
Handles merging audio files and creating TAF files.
"""

import os
import hashlib
import struct
import subprocess
import tempfile
import time
import uuid
from typing import List, Optional

from app.audio.tonie_header_pb2 import TonieHeader
from app.audio.ogg_page import (
    OggPage, 
    check_identification_header, 
    prepare_opus_tags, 
    resize_pages,
)

DATA_DIR = os.environ.get("DATA_DIR", "/app/data")
FFMPEG_BIN = os.environ.get("FFMPEG_BIN", "ffmpeg")
OPUSENC_BIN = os.environ.get("OPUSENC_BIN", "opusenc")


def merge_tracks_to_opus(
    track_files: List[str],
    project_id: int,
    group_id: int,
    bitrate: int = 96,
) -> str:
    """
    Merge multiple audio tracks into a single Opus file.
    
    Args:
        track_files: List of input audio file paths
        project_id: Project ID for output path
        group_id: Group ID for output filename
        bitrate: Opus bitrate in kbps
        
    Returns:
        Path to the merged Opus file
    """
    output_dir = f"{DATA_DIR}/uploads/{project_id}/merged"
    os.makedirs(output_dir, exist_ok=True)
    output_file = f"{output_dir}/group_{group_id}.opus"
    
    if len(track_files) == 1:
        # Single file, just convert to opus
        return convert_to_opus(track_files[0], output_file, bitrate)
    
    # Create concat file for ffmpeg
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for track_file in track_files:
            # Escape special characters in filename
            escaped = track_file.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")
        concat_file = f.name
    
    try:
        # Use ffmpeg to concat and convert
        ffmpeg_cmd = [
            FFMPEG_BIN,
            "-hide_banner",
            "-loglevel", "warning",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_file,
            "-ac", "2",
            "-ar", "48000",
            "-f", "wav",
            "-"
        ]
        
        opusenc_cmd = [
            OPUSENC_BIN,
            "--quiet",
            "--vbr",
            "--bitrate", str(bitrate),
            "-",
            output_file
        ]
        
        # Pipe ffmpeg output to opusenc
        ffmpeg_proc = subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        opusenc_proc = subprocess.Popen(opusenc_cmd, stdin=ffmpeg_proc.stdout, stderr=subprocess.PIPE)
        
        ffmpeg_proc.stdout.close()
        opusenc_proc.communicate()
        ffmpeg_proc.wait()
        
        if opusenc_proc.returncode != 0:
            raise RuntimeError(f"opusenc failed with code {opusenc_proc.returncode}")
            
    finally:
        os.unlink(concat_file)
    
    return output_file


def convert_to_opus(
    input_file: str,
    output_file: str,
    bitrate: int = 96,
) -> str:
    """
    Convert a single audio file to Opus format.
    
    Args:
        input_file: Path to input audio file
        output_file: Path for output Opus file
        bitrate: Opus bitrate in kbps
        
    Returns:
        Path to the output Opus file
    """
    ffmpeg_cmd = [
        FFMPEG_BIN,
        "-hide_banner",
        "-loglevel", "warning",
        "-i", input_file,
        "-ac", "2",
        "-ar", "48000",
        "-f", "wav",
        "-"
    ]
    
    opusenc_cmd = [
        OPUSENC_BIN,
        "--quiet",
        "--vbr",
        "--bitrate", str(bitrate),
        "-",
        output_file
    ]
    
    ffmpeg_proc = subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    opusenc_proc = subprocess.Popen(opusenc_cmd, stdin=ffmpeg_proc.stdout, stderr=subprocess.PIPE)
    
    ffmpeg_proc.stdout.close()
    opusenc_proc.communicate()
    ffmpeg_proc.wait()
    
    if opusenc_proc.returncode != 0:
        raise RuntimeError(f"opusenc failed with code {opusenc_proc.returncode}")
    
    return output_file


def get_opus_tempfile(filename: str, bitrate: int = 96):
    """
    Convert any audio file to Opus and return a file handle.
    """
    ffmpeg_process = subprocess.Popen(
        [FFMPEG_BIN, "-hide_banner", "-loglevel", "warning", "-i", filename, 
         "-ac", "2", "-ar", "48000", "-f", "wav", "-"],
        stdout=subprocess.PIPE
    )
    opusenc_process = subprocess.Popen(
        [OPUSENC_BIN, "--quiet", "--vbr", "--bitrate", str(bitrate), "-", "-"],
        stdin=ffmpeg_process.stdout, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.DEVNULL
    )

    tmp_file = tempfile.SpooledTemporaryFile()
    for c in iter(lambda: opusenc_process.stdout.read(4096), b""):
        tmp_file.write(c)
    tmp_file.seek(0)

    return tmp_file


def copy_first_and_second_page(in_file, out_file, timestamp, sha):
    """Copy and process the first two OGG pages."""
    found = OggPage.seek_to_page_header(in_file)
    if not found:
        raise RuntimeError("First ogg page not found")
    page = OggPage(in_file)
    page.serial_no = timestamp
    page.checksum = page.calc_checksum()
    check_identification_header(page)
    page.write_page(out_file, sha)

    found = OggPage.seek_to_page_header(in_file)
    if not found:
        raise RuntimeError("Second ogg page not found")
    page = OggPage(in_file)
    page.serial_no = timestamp
    page.checksum = page.calc_checksum()
    page = prepare_opus_tags(page)
    page.write_page(out_file, sha)


def skip_first_two_pages(in_file):
    """Skip the first two OGG pages."""
    found = OggPage.seek_to_page_header(in_file)
    if not found:
        raise RuntimeError("First ogg page not found")
    page = OggPage(in_file)
    check_identification_header(page)

    found = OggPage.seek_to_page_header(in_file)
    if not found:
        raise RuntimeError("Second ogg page not found")
    OggPage(in_file)


def read_all_remaining_pages(in_file):
    """Read all remaining OGG pages from file."""
    remaining_pages = []
    found = OggPage.seek_to_page_header(in_file)
    while found:
        remaining_pages.append(OggPage(in_file))
        found = OggPage.seek_to_page_header(in_file)
    return remaining_pages


def fix_tonie_header(out_file, chapters, timestamp, sha):
    """Write the Tonie header to the file."""
    tonie_header = TonieHeader()

    tonie_header.dataHash = sha.digest()
    tonie_header.dataLength = out_file.seek(0, 1) - 0x1000
    tonie_header.timestamp = timestamp

    for chapter in chapters:
        tonie_header.chapterPages.append(chapter)

    tonie_header.padding = bytes(0x100)

    header = tonie_header.SerializeToString()
    pad = 0xFFC - len(header) + 0x100
    tonie_header.padding = bytes(pad)
    header = tonie_header.SerializeToString()

    out_file.seek(0)
    out_file.write(struct.pack(">L", len(header)))
    out_file.write(header)


def create_taf_file(
    output_file: str,
    input_files: List[str],
    chapter_names: Optional[List[str]] = None,
    bitrate: int = 96,
    timestamp: Optional[int] = None,
) -> str:
    """
    Create a Tonie Audio File (.taf) from input audio files.
    
    Args:
        output_file: Output TAF file path
        input_files: List of input audio files (Opus or other formats)
        chapter_names: Optional list of chapter names
        bitrate: Opus encoding bitrate
        timestamp: Optional custom timestamp
        
    Returns:
        Path to created TAF file
    """
    if timestamp is None:
        timestamp = int(time.time())
    
    with open(output_file, "wb") as out_file:
        # Write empty header placeholder
        out_file.write(bytearray(0x1000))

        sha1 = hashlib.sha1()

        template_page = None
        chapters = []
        total_granule = 0
        next_page_no = 2
        max_size = 0x1000
        other_size = 0xE00
        last_track = False

        for index, fname in enumerate(input_files):
            if index == len(input_files) - 1:
                last_track = True

            # Check if already opus or needs conversion
            if fname.lower().endswith(".opus"):
                handle = open(fname, "rb")
            else:
                handle = get_opus_tempfile(fname, bitrate)

            try:
                if next_page_no == 2:
                    copy_first_and_second_page(handle, out_file, timestamp, sha1)
                else:
                    other_size = max_size
                    skip_first_two_pages(handle)

                pages = read_all_remaining_pages(handle)

                if template_page is None:
                    template_page = OggPage.from_page(pages[0])
                    template_page.serial_no = timestamp

                if next_page_no == 2:
                    chapters.append(0)
                else:
                    chapters.append(next_page_no)

                new_pages = resize_pages(
                    pages, max_size, other_size, template_page,
                    total_granule, next_page_no, last_track
                )

                for new_page in new_pages:
                    new_page.write_page(out_file, sha1)
                    
                last_page = new_pages[-1]
                total_granule = last_page.granule_position
                next_page_no = last_page.page_no + 1
            finally:
                handle.close()

        # Write header
        fix_tonie_header(out_file, chapters, timestamp, sha1)

    # Generate companion JSON file
    import json
    json_filename = os.path.splitext(output_file)[0] + '.json'
    json_content = {
        "no": "0",
        "model": os.path.basename(output_file),
        "audio_id": [str(timestamp)],
        "hash": [sha1.hexdigest()],
        "title": chapter_names[0] if chapter_names else "Custom Tonie",
        "series": "Custom Tonie",
        "episodes": ", ".join(chapter_names) if chapter_names else "Custom content",
        "tracks": chapter_names or [],
        "release": "0",
        "language": "de-de",
        "category": "custom",
        "pic": ""
    }
    with open(json_filename, 'w') as json_file:
        json.dump(json_content, json_file, indent=4)

    return output_file

