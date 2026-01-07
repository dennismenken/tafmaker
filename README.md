# TAFmaker

A web application for creating **TAF audio files (.taf)** – a specific audio format used by certain NFC-based audio players called Tonieboxes. Upload your audio files, organize them into groups using regex patterns, and generate properly formatted TAF files with chapters.

> **Disclaimer:** This is an independent open-source project and is **not affiliated with, endorsed by, or associated with Tonies SE, Boxine GmbH, or any of their products** (including Toniebox, Tonie figures, or Creative-Tonies). All trademarks belong to their respective owners. This software is provided for educational and personal use.

## Features

- **Project-based workflow** – Organize your audio files into projects
- **Drag & Drop upload** – Upload files or entire folders
- **Smart grouping** – Use regex patterns to automatically group tracks (e.g., by episode number)
- **Sortable groups** – Drag and drop to reorder groups and tracks
- **TAF generation** – Create .taf audio files with chapters
- **Background processing** – Jobs run in the background with progress tracking

## Supported Audio Formats

MP3, OGG, OPUS, WAV, M4A, AIFF, FLAC, AAC, M4B

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Clone the repository
git clone https://github.com/dennismenken/tafmaker.git
cd tafmaker

# Start the application
docker compose up -d

# Open in browser
open http://localhost:3000
```

### Development Setup

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Usage

1. **Create a project** – Click "Neues Projekt" to start
2. **Upload audio files** – Drag & drop files or folders
3. **Apply grouping** – Enter a regex pattern to group tracks (e.g., `\(Folge (\d+)\)`)
4. **Organize** – Rename groups and reorder as needed
5. **Create TAF** – Click "TAF erstellen" to generate the audio file
6. **Download** – Download the .taf file when complete

## Regex Grouping Examples

| Pattern | Description | Example Match |
|---------|-------------|---------------|
| `\(Folge (\d+)\)` | Episode number in parentheses | `(Folge 01)` → Group "01" |
| `Kapitel (\d+)` | Chapter number | `Kapitel 05` → Group "05" |
| `CD (\d+)` | CD number | `CD 2` → Group "2" |
| `Seite ([AB])` | Cassette side | `Seite A` → Group "A" |

## Configuration

Create a `compose.override.yaml` for custom settings:

```yaml
services:
  frontend:
    ports:
      - "8080:3000"  # Custom port
  
  backend:
    volumes:
      - /path/to/your/data:/app/data
```

## Tech Stack

- **Backend:** Python 3.13, FastAPI, SQLAlchemy, SQLite
- **Frontend:** Svelte 5, SvelteKit, TypeScript, Vite
- **Audio:** FFmpeg 8, opus-tools
- **Container:** Docker, nginx

## What is a TAF file?

TAF (Tonie Audio Format) is a specific audio container format used by certain NFC-based audio players called Tonieboxes. It contains:
- Opus-encoded audio data in OGG container format
- Chapter markers for navigation
- A custom protobuf header with metadata and checksums

This tool helps you create properly formatted TAF files from your own audio content for use with compatible devices and community-developed firmware.

## Credits

TAF file generation based on [audio2tonie](https://github.com/marco79cgn/audio2tonie) by marco79cgn.

## License

This project is licensed under the [GNU General Public License v3.0](LICENSE) (GPL-3.0).

This is required because the TAF generation code is derived from [audio2tonie](https://github.com/marco79cgn/audio2tonie), which is licensed under GPL-3.0.
