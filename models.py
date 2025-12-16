from enum import Enum
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobType(str, Enum):
    TEXT_TO_IMAGE = "text_to_image"
    IMAGE_TO_IMAGE = "image_to_image"


class TextToImageRequest(BaseModel):
    prompt: str
    response_modalities: Optional[List[str]] = ["TEXT", "IMAGE"]


class ImageToImageRequest(BaseModel):
    prompt: str


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    job_type: JobType
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    text_response: Optional[str] = None
    image_url: Optional[str] = None  # Static URL to the generated image


class Job(BaseModel):
    job_id: str
    job_type: JobType
    status: JobStatus
    prompt: str
    input_image_path: Optional[str] = None
    output_image_path: Optional[str] = None
    text_response: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    response_modalities: List[str] = ["TEXT", "IMAGE"]


class Draft(BaseModel):
    draft_id: str
    name: str
    prompt: str
    draft_type: JobType
    created_at: datetime
    updated_at: datetime
    images: List[str] = []  # List of image paths/URLs


class DraftCreateRequest(BaseModel):
    name: str
    prompt: str
    draft_type: str = "text_to_image"
    images: List[str] = []


class DraftUpdateRequest(BaseModel):
    name: Optional[str] = None
    prompt: Optional[str] = None
    images: Optional[List[str]] = None


class Settings(BaseModel):
    auto_title_enabled: bool = False


class SettingsUpdateRequest(BaseModel):
    auto_title_enabled: Optional[bool] = None


class ImprovePromptRequest(BaseModel):
    prompt: str
    guide: Optional[str] = None


class ImprovePromptResponse(BaseModel):
    improved_prompt: str
    colors: List[str] = []  # List of 3 hex color codes extracted from the prompt
