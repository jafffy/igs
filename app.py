import json
import uuid
from pathlib import Path
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from models import (
    TextToImageRequest, JobResponse, JobStatus, JobType,
    Draft, DraftCreateRequest, DraftUpdateRequest,
    Settings, SettingsUpdateRequest,
    ImprovePromptRequest, ImprovePromptResponse
)
from title_generator import generate_title
from prompt_improver import improve_prompt
from color_analyzer import analyze_colors
from job_queue import JobQueue


BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
UPLOADS_DIR = STATIC_DIR / "uploads"
DRAFTS_FILE = BASE_DIR / "drafts.json"

STATIC_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

job_queue = JobQueue(static_dir=STATIC_DIR)

# Draft storage with file persistence
drafts: dict[str, Draft] = {}


def load_drafts() -> dict[str, Draft]:
    """Load drafts from the JSON file."""
    if not DRAFTS_FILE.exists():
        return {}
    with open(DRAFTS_FILE, "r") as f:
        data = json.load(f)
    return {
        draft_id: Draft(**draft_data)
        for draft_id, draft_data in data.items()
    }


def save_drafts():
    """Save drafts to the JSON file."""
    data = {
        draft_id: draft.model_dump(mode="json")
        for draft_id, draft in drafts.items()
    }
    with open(DRAFTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# In-memory settings storage
settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global drafts
    drafts = load_drafts()
    job_queue.start_worker()
    yield
    await job_queue.stop_worker()


app = FastAPI(
    title="Image Generation Service",
    description="Text-to-Image and Image-to-Image generation using Gemini",
    version="1.0.0",
    lifespan=lifespan
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the web UI."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/text-to-image", response_model=JobResponse)
async def text_to_image(request: TextToImageRequest):
    """Submit a text-to-image generation job."""
    job = job_queue.create_text_to_image_job(
        prompt=request.prompt,
        response_modalities=request.response_modalities
    )
    await job_queue.enqueue(job)

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        job_type=job.job_type,
        created_at=job.created_at
    )


@app.post("/api/image-to-image", response_model=JobResponse)
async def image_to_image(
    image: UploadFile = File(...),
    prompt: str = Form(...)
):
    """Submit an image-to-image generation job."""
    upload_path = UPLOADS_DIR / f"{uuid.uuid4()}_{image.filename}"
    with open(upload_path, "wb") as f:
        content = await image.read()
        f.write(content)

    job = job_queue.create_image_to_image_job(
        prompt=prompt,
        input_image_path=str(upload_path)
    )
    await job_queue.enqueue(job)

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        job_type=job.job_type,
        created_at=job.created_at
    )


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str):
    """Get the status of a job."""
    job = job_queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Generate static image URL if job is completed and has an output image
    image_url = None
    if job.status == JobStatus.COMPLETED and job.output_image_path:
        image_url = f"/static/{job.job_id}.png"

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        job_type=job.job_type,
        created_at=job.created_at,
        completed_at=job.completed_at,
        error=job.error,
        text_response=job.text_response,
        image_url=image_url
    )


@app.get("/api/jobs/{job_id}/result")
async def get_job_result(job_id: str):
    """Get the generated image for a completed job."""
    job = job_queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed. Current status: {job.status}"
        )

    if not job.output_image_path:
        raise HTTPException(
            status_code=404,
            detail="No image was generated for this job"
        )

    return FileResponse(
        job.output_image_path,
        media_type="image/png",
        filename=f"{job_id}.png"
    )


# Draft endpoints
@app.post("/api/drafts", response_model=Draft)
async def create_draft(request: DraftCreateRequest):
    """Create a new draft."""
    draft_id = str(uuid.uuid4())
    now = datetime.now()

    # Auto-generate title if enabled
    name = request.name
    if settings.auto_title_enabled and request.prompt:
        try:
            name = await generate_title(request.prompt)
        except Exception:
            pass  # Fall back to provided name on error

    draft = Draft(
        draft_id=draft_id,
        name=name,
        prompt=request.prompt,
        draft_type=JobType(request.draft_type),
        created_at=now,
        updated_at=now,
        images=request.images
    )
    drafts[draft_id] = draft
    save_drafts()
    return draft


@app.get("/api/drafts", response_model=List[Draft])
async def list_drafts():
    """List all drafts."""
    return list(drafts.values())


@app.get("/api/drafts/{draft_id}", response_model=Draft)
async def get_draft(draft_id: str):
    """Get a specific draft."""
    if draft_id not in drafts:
        raise HTTPException(status_code=404, detail="Draft not found")
    return drafts[draft_id]


@app.put("/api/drafts/{draft_id}", response_model=Draft)
async def update_draft(draft_id: str, request: DraftUpdateRequest):
    """Update an existing draft."""
    if draft_id not in drafts:
        raise HTTPException(status_code=404, detail="Draft not found")

    draft = drafts[draft_id]
    if request.name is not None:
        draft.name = request.name
    if request.prompt is not None:
        draft.prompt = request.prompt
    if request.images is not None:
        draft.images = request.images
    draft.updated_at = datetime.now()
    drafts[draft_id] = draft
    save_drafts()
    return draft


@app.delete("/api/drafts/{draft_id}")
async def delete_draft(draft_id: str):
    """Delete a draft."""
    if draft_id not in drafts:
        raise HTTPException(status_code=404, detail="Draft not found")
    del drafts[draft_id]
    save_drafts()
    return {"message": "Draft deleted"}


# Settings endpoints
@app.get("/api/settings", response_model=Settings)
async def get_settings():
    """Get current settings."""
    return settings


@app.put("/api/settings", response_model=Settings)
async def update_settings(request: SettingsUpdateRequest):
    """Update settings."""
    global settings
    if request.auto_title_enabled is not None:
        settings.auto_title_enabled = request.auto_title_enabled
    return settings


@app.post("/api/improve-prompt", response_model=ImprovePromptResponse)
async def improve_prompt_endpoint(
    prompt: str = Form(...),
    guide: Optional[str] = Form(None),
    pdf: Optional[UploadFile] = File(None)
):
    """Improve an image generation prompt using Claude AI."""
    pdf_path = None

    if pdf and pdf.filename:
        # Save PDF to temporary location
        pdf_path = UPLOADS_DIR / f"{uuid.uuid4()}_{pdf.filename}"
        with open(pdf_path, "wb") as f:
            content = await pdf.read()
            f.write(content)
        pdf_path = str(pdf_path)

    improved = await improve_prompt(prompt, guide, pdf_path)

    # Analyze colors from the improved prompt
    colors = await analyze_colors(improved)

    return ImprovePromptResponse(improved_prompt=improved, colors=colors)


if __name__ == "__main__":
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description="Image Generation Service")
    parser.add_argument("--port", type=int, default=8000, help="Port to run the server on")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind the server to")
    args = parser.parse_args()

    uvicorn.run(app, host=args.host, port=args.port)
