# igs - Image Generation Service

A FastAPI-based web service for image generation using Google Gemini.

## Features

- Text-to-Image generation
- Image-to-Image generation
- Async job queue for background processing
- Draft management for saving prompts
- Auto-generate draft titles using Claude AI (optional)
- Web UI with settings pane

## Requirements

- Python 3.10+
- Google Gemini API key
- Anthropic API key (optional, for auto-title feature)

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set your Google Gemini API key:

```bash
export GOOGLE_API_KEY=your_api_key
```

For auto-title feature (optional):

```bash
export ANTHROPIC_API_KEY=your_api_key
```

## Usage

```bash
python app.py --host 0.0.0.0 --port 8000
```

Then open http://localhost:8000 in your browser.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Web UI |
| POST | `/api/text-to-image` | Submit text-to-image job |
| POST | `/api/image-to-image` | Submit image-to-image job |
| GET | `/api/jobs/{job_id}` | Get job status |
| GET | `/api/jobs/{job_id}/result` | Get generated image |
| POST | `/api/drafts` | Create draft |
| GET | `/api/drafts` | List drafts |
| GET | `/api/drafts/{draft_id}` | Get draft |
| PUT | `/api/drafts/{draft_id}` | Update draft |
| DELETE | `/api/drafts/{draft_id}` | Delete draft |
| GET | `/api/settings` | Get settings |
| PUT | `/api/settings` | Update settings |
