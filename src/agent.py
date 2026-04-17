"""
Instagram AI Agent orchestrator.

Uses Claude's tool-use (agentic loop) to respond to natural language
requests about Instagram engagement, content strategy, and follower tracking.
"""

from __future__ import annotations

import json
import os
from typing import Any

import anthropic

from .content_suggester import ContentSuggester
from .engagement_analyzer import EngagementAnalyzer
from .follower_tracker import FollowerTracker
from .instagram_client import InstagramClient, InstagramAPIError

TOOLS: list[dict[str, Any]] = [
    {
        "name": "analyze_engagement",
        "description": (
            "Analisa o engajamento da conta do Instagram nos últimos posts. "
            "Retorna taxa de engajamento, melhores horários, tipos de conteúdo "
            "que mais performam e um resumo geral da conta."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "post_limit": {
                    "type": "integer",
                    "description": "Número de posts recentes para analisar (padrão: 25, máx: 50)",
                    "default": 25,
                }
            },
            "required": [],
        },
    },
    {
        "name": "suggest_content_scripts",
        "description": (
            "Gera roteiros de postagem personalizados para impulsionar o engajamento, "
            "baseados nos dados reais de desempenho da conta."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Tema principal do conteúdo (opcional). Ex: 'alimentação saudável', 'fitness'",
                },
                "style": {
                    "type": "string",
                    "description": "Estilo do conteúdo",
                    "enum": ["educativo", "motivacional", "entretenimento", "vendas", "storytelling", "tutorial"],
                    "default": "educativo",
                },
                "count": {
                    "type": "integer",
                    "description": "Quantidade de roteiros a gerar (1-5)",
                    "default": 3,
                },
            },
            "required": [],
        },
    },
    {
        "name": "analyze_content_strategy",
        "description": (
            "Gera uma análise estratégica completa do conteúdo e um plano de ação "
            "para melhorar o desempenho do Instagram."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "analyze_followers",
        "description": (
            "Analisa seguidores e pessoas que pararam de te seguir. "
            "Usa os arquivos de exportação de dados do Instagram. "
            "Para usar, informe os caminhos dos arquivos followers_1.json e following.json "
            "exportados pelo Instagram."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "followers_file": {
                    "type": "string",
                    "description": "Caminho para o arquivo followers_1.json exportado do Instagram",
                },
                "following_file": {
                    "type": "string",
                    "description": "Caminho para o arquivo following.json exportado do Instagram",
                },
                "use_saved_snapshot": {
                    "type": "boolean",
                    "description": "Se true, usa snapshots salvos anteriormente (sem precisar de arquivos de exportação)",
                    "default": False,
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_account_overview",
        "description": "Retorna informações básicas da conta do Instagram (seguidores, seguindo, posts).",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]

SYSTEM_PROMPT = """Você é um agente especialista em Instagram e marketing digital.
Você tem acesso a ferramentas que buscam dados reais da conta do Instagram do usuário.

Suas capacidades:
1. Analisar engajamento e métricas de desempenho dos posts
2. Sugerir roteiros de postagem personalizados e estratégias de conteúdo
3. Identificar pessoas que o usuário segue mas pararam de segui-lo de volta

Sempre responda em português do Brasil, de forma clara e objetiva.
Ao apresentar dados numéricos, use formatação visual (tabelas, listas) quando possível.
Quando sugerir roteiros, apresente-os de forma estruturada e pronta para uso."""


class InstagramAgent:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY must be set in .env")
        self.anthropic = anthropic.Anthropic(api_key=api_key)

        try:
            self.instagram = InstagramClient()
            self.analyzer = EngagementAnalyzer(self.instagram)
            self.suggester = ContentSuggester()
        except (InstagramAPIError, ValueError) as e:
            raise RuntimeError(str(e)) from e

        self.tracker = FollowerTracker()
        self._summary_cache: Any = None

    def chat(self, user_message: str) -> str:
        """Process a user message through the agentic loop and return the response."""
        messages = [{"role": "user", "content": user_message}]
        return self._run_loop(messages)

    def _run_loop(self, messages: list[dict]) -> str:
        while True:
            response = self.anthropic.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                return _extract_text(response)

            if response.stop_reason != "tool_use":
                return _extract_text(response)

            # Process tool calls
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = self._execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False),
                    })

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

    def _execute_tool(self, name: str, inputs: dict) -> Any:
        try:
            if name == "get_account_overview":
                return self.instagram.get_account()

            if name == "analyze_engagement":
                limit = min(inputs.get("post_limit", 25), 50)
                self._summary_cache = self.analyzer.analyze(post_limit=limit)
                return self._summary_cache.to_dict()

            if name == "suggest_content_scripts":
                if self._summary_cache is None:
                    self._summary_cache = self.analyzer.analyze()
                return self.suggester.suggest_scripts(
                    summary=self._summary_cache,
                    topic=inputs.get("topic", ""),
                    style=inputs.get("style", "educativo"),
                    count=min(inputs.get("count", 3), 5),
                )

            if name == "analyze_content_strategy":
                if self._summary_cache is None:
                    self._summary_cache = self.analyzer.analyze()
                return {"strategy": self.suggester.analyze_content_strategy(self._summary_cache)}

            if name == "analyze_followers":
                if inputs.get("use_saved_snapshot"):
                    report = self.tracker.load_from_snapshots()
                else:
                    followers_file = inputs.get("followers_file", "")
                    following_file = inputs.get("following_file", "")
                    if not followers_file or not following_file:
                        return {
                            "error": (
                                "Forneça os caminhos para followers_file e following_file. "
                                "Exporte seus dados em: Configurações do Instagram → "
                                "Sua atividade → Baixar suas informações"
                            )
                        }
                    report = self.tracker.load_from_instagram_export(followers_file, following_file)
                return report.to_dict()

            return {"error": f"Ferramenta desconhecida: {name}"}

        except Exception as e:
            return {"error": str(e)}


def _extract_text(response: anthropic.types.Message) -> str:
    for block in response.content:
        if hasattr(block, "text"):
            return block.text
    return ""
