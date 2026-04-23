import anthropic

SUMMARY_PROMPT = """Summarize this Claude Code agent's recent terminal activity in 3-5 lines.
Include: actions taken, decisions made, files modified, errors found.
Be concise and specific. Terminal output:

{buffer_text}"""

class ContextEngine:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.client = anthropic.Anthropic(api_key=api_key)

    async def _call_claude(self, prompt: str) -> str:
        response = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text

    async def auto_summary(self, buffer_text: str) -> str:
        prompt = SUMMARY_PROMPT.format(buffer_text=buffer_text[-3000:])
        return await self._call_claude(prompt)

    def format_context(self, source_name: str, content: str) -> str:
        return (
            f"--- context from {source_name} ---\n"
            f"{content}\n"
            f"--- end context ---"
        )

    async def transfer(
        self, source_name: str, buffer_text: str, mode: str, manual_text: str = ""
    ) -> str:
        parts = []
        if mode in ("auto", "both"):
            summary = await self.auto_summary(buffer_text)
            parts.append(summary)
        if mode in ("manual", "both") and manual_text:
            parts.append(manual_text)
        content = "\n\n".join(parts)
        return self.format_context(source_name, content)
