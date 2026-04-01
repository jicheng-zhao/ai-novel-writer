"""Novel Writing Agent powered by LangChain."""

import os
import re

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI

from agent.prompts import (
    CONTINUE_TEMPLATE,
    NOVEL_WRITER_SYSTEM_PROMPT,
    STORY_START_TEMPLATE,
)

# Matches "第X章" where X is a number
_CHAPTER_RE = re.compile(r"第(\d+)章")


class NovelAgent:
    """An interactive novel writing agent that maintains conversation context."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model_name: str = "gpt-4o",
    ):
        self.llm = ChatOpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("OPENAI_BASE_URL"),
            model=model_name or os.getenv("MODEL_NAME", "gpt-4o"),
            temperature=0.8,
            max_tokens=4096,
        )

        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=NOVEL_WRITER_SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}"),
        ])

        self.chain = self.prompt | self.llm

        self._histories: dict[str, InMemoryChatMessageHistory] = {}
        self._chapter: dict[str, int] = {}  # current chapter per session

        self.chain_with_history = RunnableWithMessageHistory(
            self.chain,
            self._get_history,
            input_messages_key="input",
            history_messages_key="history",
        )

    def _get_history(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self._histories:
            self._histories[session_id] = InMemoryChatMessageHistory()
        return self._histories[session_id]

    @staticmethod
    def _extract_max_chapter(text: str) -> int | None:
        """Find the highest chapter number mentioned in text."""
        matches = _CHAPTER_RE.findall(text)
        if matches:
            return max(int(n) for n in matches)
        return None

    def _update_chapter(self, reply: str, session_id: str) -> None:
        """Update the chapter counter from the agent's reply."""
        max_ch = self._extract_max_chapter(reply)
        if max_ch is not None:
            self._chapter[session_id] = max_ch

    def start_story(
        self,
        background: str,
        protagonist: str,
        supporting_characters: str,
        initial_plot: str,
        session_id: str = "default",
    ) -> str:
        """Start a new story with structured settings."""
        self.reset(session_id)
        self._chapter[session_id] = 0  # will become 1 after reply

        first_message = STORY_START_TEMPLATE.format(
            background=background,
            protagonist=protagonist,
            supporting_characters=supporting_characters,
            initial_plot=initial_plot,
        )
        reply = self._raw_chat(first_message, session_id)
        self._update_chapter(reply, session_id)
        return reply

    def chat(self, user_input: str, session_id: str = "default") -> str:
        """Send a message and get the novel continuation."""
        current = self._chapter.get(session_id, 0)
        next_chapter = current + 1

        wrapped = CONTINUE_TEMPLATE.format(
            chapter=next_chapter,
            user_input=user_input,
        )
        reply = self._raw_chat(wrapped, session_id)
        self._update_chapter(reply, session_id)
        return reply

    def _raw_chat(self, text: str, session_id: str) -> str:
        """Send raw text to the chain and return the response."""
        config = {"configurable": {"session_id": session_id}}
        response = self.chain_with_history.invoke(
            {"input": text},
            config=config,
        )
        return response.content

    def reset(self, session_id: str = "default") -> None:
        """Reset the conversation history to start a new story."""
        if session_id in self._histories:
            self._histories[session_id].clear()
        self._chapter.pop(session_id, None)

    def get_history_length(self, session_id: str = "default") -> int:
        """Return the number of messages in the session history."""
        history = self._histories.get(session_id)
        if history is None:
            return 0
        return len(history.messages)

    def get_current_chapter(self, session_id: str = "default") -> int:
        """Return the current chapter number."""
        return self._chapter.get(session_id, 0)
