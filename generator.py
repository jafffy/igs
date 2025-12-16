from typing import Optional, List, Tuple
from google import genai
from google.genai import types
from PIL import Image
import io


class ImageGenerator:
    def __init__(self):
        self.client = genai.Client()
        self.model = "gemini-3-pro-image-preview"

    def text_to_image(
        self,
        prompt: str,
        response_modalities: List[str] = ["TEXT", "IMAGE"]
    ) -> Tuple[Optional[Image.Image], Optional[str]]:
        """
        Generate an image from a text prompt.

        Args:
            prompt: The text prompt describing the image to generate
            response_modalities: List of response types (TEXT, IMAGE)

        Returns:
            Tuple of (generated_image, text_response)
        """
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=response_modalities
            )
        )

        generated_image = None
        text_response = None

        for part in response.candidates[0].content.parts:
            if part.text is not None:
                text_response = part.text
            elif part.inline_data is not None:
                image_bytes = part.inline_data.data
                generated_image = Image.open(io.BytesIO(image_bytes))

        return generated_image, text_response

    def image_to_image(
        self,
        input_image: Image.Image,
        prompt: str
    ) -> Tuple[Optional[Image.Image], Optional[str]]:
        """
        Transform an image based on a text prompt.

        Args:
            input_image: The input PIL Image to transform
            prompt: The text prompt describing the transformation

        Returns:
            Tuple of (generated_image, text_response)
        """
        response = self.client.models.generate_content(
            model=self.model,
            contents=[prompt, input_image],
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"]
            )
        )

        generated_image = None
        text_response = None

        for part in response.candidates[0].content.parts:
            if part.text is not None:
                text_response = part.text
            elif part.inline_data is not None:
                image_bytes = part.inline_data.data
                generated_image = Image.open(io.BytesIO(image_bytes))

        return generated_image, text_response


# Singleton instance
generator = ImageGenerator()
