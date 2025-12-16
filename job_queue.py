import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path
from PIL import Image

from models import Job, JobStatus, JobType
from generator import generator


class JobQueue:
    def __init__(self, static_dir: Path):
        self.jobs: Dict[str, Job] = {}
        self.queue: asyncio.Queue = asyncio.Queue()
        self.static_dir = static_dir
        self._worker_task: Optional[asyncio.Task] = None

    def create_text_to_image_job(
        self,
        prompt: str,
        response_modalities: list[str]
    ) -> Job:
        """Create a new text-to-image job."""
        job_id = str(uuid.uuid4())
        job = Job(
            job_id=job_id,
            job_type=JobType.TEXT_TO_IMAGE,
            status=JobStatus.PENDING,
            prompt=prompt,
            created_at=datetime.now(),
            response_modalities=response_modalities
        )
        self.jobs[job_id] = job
        return job

    def create_image_to_image_job(
        self,
        prompt: str,
        input_image_path: str
    ) -> Job:
        """Create a new image-to-image job."""
        job_id = str(uuid.uuid4())
        job = Job(
            job_id=job_id,
            job_type=JobType.IMAGE_TO_IMAGE,
            status=JobStatus.PENDING,
            prompt=prompt,
            input_image_path=input_image_path,
            created_at=datetime.now()
        )
        self.jobs[job_id] = job
        return job

    async def enqueue(self, job: Job):
        """Add a job to the processing queue."""
        await self.queue.put(job.job_id)

    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID."""
        return self.jobs.get(job_id)

    async def _process_job(self, job: Job):
        """Process a single job."""
        job.status = JobStatus.PROCESSING

        try:
            if job.job_type == JobType.TEXT_TO_IMAGE:
                image, text = await asyncio.to_thread(
                    generator.text_to_image,
                    job.prompt,
                    job.response_modalities
                )
            else:
                input_image = Image.open(job.input_image_path)
                image, text = await asyncio.to_thread(
                    generator.image_to_image,
                    input_image,
                    job.prompt
                )

            if image:
                output_path = self.static_dir / f"{job.job_id}.png"
                image.save(output_path)
                job.output_image_path = str(output_path)

            job.text_response = text
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now()

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.now()

    async def worker(self):
        """Background worker that processes jobs from the queue."""
        while True:
            job_id = await self.queue.get()
            job = self.jobs.get(job_id)

            if job:
                await self._process_job(job)

            self.queue.task_done()

    def start_worker(self):
        """Start the background worker."""
        self._worker_task = asyncio.create_task(self.worker())

    async def stop_worker(self):
        """Stop the background worker."""
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
