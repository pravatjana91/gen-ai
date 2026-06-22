import os
from typing import List
from anthropic import Anthropic, HUMAN_PROMPT, AI_PROMPT

class RAGClient:
    def __init__(self, api_key: str = None, model: str = "claude-3.5"): 
        self.api_key = api_key
        self.model = model
        self.client = Anthropic(api_key=api_key) if api_key else None

    def generate_answer(self, ticket_id: str, context: List[dict], question: str) -> str:
        if not self.api_key or not self.client:
            return (
                "Claude API key is not configured.\n"
                "Retrieved ticket context:\n"
                + "\n\n".join(self._format_context(context))
            )

        prompt = self._build_prompt(ticket_id, context, question)
        response = self.client.completions.create(
            model=self.model,
            prompt=HUMAN_PROMPT + prompt + AI_PROMPT,
            max_tokens_to_sample=500,
            temperature=0.3,
        )
        return response["completion"].strip()

    def _build_prompt(self, ticket_id: str, context: List[dict], question: str) -> str:
        context_text = "\n\n".join(self._format_context(context))
        return (
            f"Ticket ID: {ticket_id}\n"
            f"Context from linked Jira tickets:\n{context_text}\n\n"
            f"Question: {question}\n"
            "Answer using only the provided context. If the context does not contain the answer, say you don't know."
        )

    @staticmethod
    def _format_context(context: List[dict]) -> List[str]:
        formatted = []
        for item in context:
            formatted.append(
                f"[{item.get('ticket_id')}]: {item.get('summary')}\nDescription: {item.get('description')}\nStatus: {item.get('status')}\nAssignee: {item.get('assignee')}"
            )
        return formatted
