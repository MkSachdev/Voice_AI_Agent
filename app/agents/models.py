"""LangChain model adapters.

Offline mode uses a small deterministic LangChain chat model so the demo can run
without credentials. Set OPENAI_API_KEY to use a real chat model with the same prompts
and structured-output parser.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.extraction import ExtractedDetails, extract_details


REPLY_START = "\n---CUSTOMER_REPLY---\n"
REPLY_END = "\n---END_CUSTOMER_REPLY---"


class MockChatModel(BaseChatModel):
    """A reproducible stand-in for an LLM; it is not presented as a trained model."""

    mode: str = "extract"

    @property
    def _llm_type(self) -> str:
        return "voice_ai_agent_deterministic_chat_model"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        del stop, run_manager, kwargs
        content = "\n".join(str(message.content) for message in messages)
        if self.mode == "extract":
            reply = content.split(REPLY_START, 1)[-1].split(REPLY_END, 1)[0].strip()
            # If a prompt did not contain the delimiter, use the last human message.
            if not reply or reply == content:
                reply = str(messages[-1].content)
            return self._json_result(extract_details(reply))
        if self.mode == "faq":
            context = content.split("CONTEXT:", 1)[-1].split("QUESTION:", 1)[0].strip()
            question = content.split("QUESTION:", 1)[-1].strip()
            if not context or context.lower().startswith("no relevant"):
                return self._text_result("I don't have that information in our FAQ or price list. I'll pass this to a human.")
            # Return the retrieved answer, not a made-up price.
            match = re.search(r"A:\s*([^\n]+)", context)
            answer = match.group(1).strip() if match else context
            return self._text_result(answer)
        raise ValueError(f"Unknown mock model mode: {self.mode}")

    @staticmethod
    def _json_result(value: dict) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(value, ensure_ascii=False)))])

    @staticmethod
    def _text_result(value: str) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=value))])


def get_chat_model(mode: str = "extract"):
    if os.getenv("OPENAI_API_KEY"):
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0)
    return MockChatModel(mode=mode)


def get_extraction_chain():
    """Build a LangChain prompt -> model -> structured Pydantic parser chain."""
    parser = PydanticOutputParser(pydantic_object=ExtractedDetails)
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You extract repair-visit details from a customer reply. Return only JSON matching "
                "this schema: {format_instructions}. Use null for missing values and false for flags. "
                "Support English and Hindi. Do not invent missing details.",
            ),
            (
                "human",
                REPLY_START + "{reply}" + REPLY_END,
            ),
        ]
    ).partial(format_instructions=parser.get_format_instructions())
    return prompt | get_chat_model("extract") | parser


def get_faq_chain():
    """Build the RAG answer chain; retrieved context is supplied at invocation."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Answer only from the supplied FAQ context. If the context does not contain the answer, "
                "say that you do not know and request human review. Do not guess prices.",
            ),
            ("human", "CONTEXT:\n{context}\nQUESTION:\n{question}"),
        ]
    )
    return prompt | get_chat_model("faq") | StrOutputParser()
