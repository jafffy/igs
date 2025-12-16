from typing import Optional
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock


async def improve_prompt(prompt: str, guide: Optional[str] = None) -> str:
    """
    Improve an image generation prompt to be more detailed and effective.

    Args:
        prompt: The original image generation prompt
        guide: Optional user guidance on how to improve the prompt

    Returns:
        An improved, more detailed prompt
    """
    system_prompt = """You are an expert at crafting image generation prompts.
Your task is to improve the given prompt to be more detailed, descriptive, and effective for image generation.

Guidelines:
- Add specific details about composition, lighting, style, and atmosphere
- Include relevant artistic styles or techniques when appropriate
- Keep the core intent of the original prompt
- Make the prompt more vivid and descriptive
- Return only the improved prompt text, nothing else"""

    if guide:
        system_prompt += f"""

User's specific guidance for improvement:
{guide}

Follow the user's guidance while improving the prompt."""

    options = ClaudeAgentOptions(system_prompt=system_prompt)

    improved_text = ""
    async for message in query(
        prompt=f"Improve this image generation prompt: {prompt}",
        options=options
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    improved_text += block.text

    return improved_text.strip()
