from typing import List
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock
import json
import re


async def analyze_colors(prompt: str) -> List[str]:
    """
    Analyze an image generation prompt and extract the three main colors
    that would likely be prominent in the resulting image.

    Args:
        prompt: The image generation prompt to analyze

    Returns:
        A list of three hex color codes (e.g., ["#FF5733", "#3498DB", "#2ECC71"])
    """
    system_prompt = """You are an expert at analyzing image generation prompts and predicting the dominant colors that would appear in the resulting image.

Your task is to analyze the given prompt and identify the THREE most prominent/important colors that would likely appear in the generated image.

Guidelines:
- Consider the subject matter, setting, lighting, and mood described in the prompt
- Think about what colors would dominate the composition
- Include background colors, subject colors, and accent colors
- Return colors as hex codes

You MUST respond with ONLY a valid JSON array containing exactly 3 hex color codes, like this:
["#FF5733", "#3498DB", "#2ECC71"]

No other text or explanation, just the JSON array."""

    options = ClaudeAgentOptions(system_prompt=system_prompt)

    response_text = ""
    async for message in query(
        prompt=f"Analyze this image generation prompt and return the 3 main colors as hex codes:\n\n{prompt}",
        options=options
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text

    # Parse the JSON response
    response_text = response_text.strip()

    # Try to extract JSON array from the response
    json_match = re.search(r'\[.*?\]', response_text, re.DOTALL)
    if json_match:
        try:
            colors = json.loads(json_match.group())
            # Validate that we have exactly 3 valid hex colors
            if isinstance(colors, list) and len(colors) >= 3:
                valid_colors = []
                for color in colors[:3]:
                    if isinstance(color, str) and re.match(r'^#[0-9A-Fa-f]{6}$', color):
                        valid_colors.append(color.upper())
                if len(valid_colors) == 3:
                    return valid_colors
        except json.JSONDecodeError:
            pass

    # Return default colors if parsing fails
    return ["#808080", "#404040", "#C0C0C0"]
