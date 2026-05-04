from __future__ import annotations

import json
from typing import Any


class OpenAIResponsesLLM:
    def __init__(self, *, api_key: str, model: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url

    def generate(self, *, system_prompt: str, user_message: str) -> str:
        client = self._client()
        response = client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return str(response.output_text)

    def _client(self):
        try:
            from openai import OpenAI
        except ModuleNotFoundError as exc:
            raise RuntimeError("OpenAI responses require the openai Python package.") from exc

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        return OpenAI(**client_kwargs)


class OpenAIMemoryExtractionClient:
    def __init__(self, *, api_key: str, model: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url

    def extract_facts(
        self,
        events: list[dict[str, Any]],
        *,
        subject_name: str | None = None,
    ) -> list[dict[str, Any]]:
        client = self._client()
        response = client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "你是长期记忆抽取器。只抽取可长期复用、可被证据追溯的人物事实。"
                        "把用户口中的“你/她/对方”解析为目标人物。不要编造原文没有的信息。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "subject_name": subject_name or "她",
                            "events": events,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "memory_extraction",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "facts": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "additionalProperties": False,
                                    "properties": {
                                        "subject": {"type": "string"},
                                        "predicate": {
                                            "type": "string",
                                            "enum": ["likes", "dislikes", "habit", "relationship", "profile_trait", "other"],
                                        },
                                        "object": {"type": "string"},
                                        "confidence": {"type": "number"},
                                        "excerpt": {"type": "string"},
                                        "happened_at": {"type": "string"},
                                        "source_name": {"type": "string"},
                                    },
                                    "required": [
                                        "subject",
                                        "predicate",
                                        "object",
                                        "confidence",
                                        "excerpt",
                                        "happened_at",
                                        "source_name",
                                    ],
                                },
                            }
                        },
                        "required": ["facts"],
                    },
                }
            },
        )
        payload = json.loads(str(response.output_text))
        facts = payload.get("facts", [])
        return [fact for fact in facts if isinstance(fact, dict)]

    def _client(self):
        try:
            from openai import OpenAI
        except ModuleNotFoundError as exc:
            raise RuntimeError("OpenAI memory extraction requires the openai Python package.") from exc

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        return OpenAI(**client_kwargs)


class OpenAIRetrievalQueryPlannerClient:
    def __init__(self, *, api_key: str, model: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url

    def plan_query(self, *, query: str, persona_summary: str | None = None) -> dict[str, Any]:
        client = self._client()
        response = client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "你是 RAG 检索查询规划器。把用户问题改写成适合长期记忆与原始资料检索的查询。"
                        "只生成检索用词，不回答问题，不编造事实。semantic_query 保留核心语义；"
                        "keywords 给出实体、地点、事件、情绪、物品等可检索词；expanded_queries 给出少量同义检索句。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "query": query,
                            "persona_summary": persona_summary,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "retrieval_query_plan",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "semantic_query": {"type": "string"},
                            "keywords": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "expanded_queries": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": ["semantic_query", "keywords", "expanded_queries"],
                    },
                }
            },
        )
        payload = json.loads(str(response.output_text))
        return payload if isinstance(payload, dict) else {}

    def _client(self):
        try:
            from openai import OpenAI
        except ModuleNotFoundError as exc:
            raise RuntimeError("OpenAI retrieval query planning requires the openai Python package.") from exc

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        return OpenAI(**client_kwargs)
