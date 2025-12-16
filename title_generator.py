import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock


async def generate_title(prompt: str) -> str:
    """
    Generate a concise title for a draft based on its prompt content.

    Args:
        prompt: The draft prompt content

    Returns:
        A concise title (max 50 characters)
    """
    options = ClaudeAgentOptions(
        system_prompt="You are a title generation expert. Generate only a single, concise title (max 50 characters) for the given image generation prompt. Return only the title text, nothing else."
    )

    title_text = ""
    async for message in query(
        prompt=f"Generate a title for this image generation prompt: {prompt}",
        options=options
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    title_text += block.text

    title = title_text.strip()
    return title[:50] if len(title) > 50 else title
