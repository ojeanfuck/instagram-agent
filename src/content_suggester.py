"""AI-powered content script suggester using Claude."""

from __future__ import annotations

import json
import os
from typing import Any

import anthropic

from .engagement_analyzer import AccountSummary

MEDIA_TYPE_LABELS = {
    "IMAGE": "foto",
    "VIDEO": "vídeo",
    "CAROUSEL_ALBUM": "carrossel",
    "REELS": "reel",
}

SYSTEM_PROMPT = """Você é um especialista em marketing de conteúdo para Instagram.
Seu objetivo é criar roteiros e sugestões de postagens altamente engajantes,
baseados nos dados reais de desempenho da conta.
Sempre responda em português do Brasil.
Seja criativo, use emojis estrategicamente e crie ganchos irresistíveis."""


class ContentSuggester:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY must be set in .env")
        self.client = anthropic.Anthropic(api_key=api_key)

    def suggest_scripts(
        self,
        summary: AccountSummary,
        topic: str = "",
        style: str = "educativo",
        count: int = 3,
    ) -> list[dict[str, Any]]:
        """Generate N content scripts based on account performance data."""
        context = _build_context(summary)
        topic_hint = f'O tema principal deve ser: "{topic}".' if topic else "Escolha temas relevantes para o nicho da conta."
        style_label = style

        prompt = f"""Com base nos seguintes dados de desempenho da conta do Instagram:

{context}

Crie {count} roteiros de postagem completos seguindo estas diretrizes:
- Estilo: {style_label}
- {topic_hint}
- Tipo de conteúdo preferido: {MEDIA_TYPE_LABELS.get(summary.best_media_type, summary.best_media_type)}
- Melhor horário para postar: {summary.best_posting_hour}h (use isso na sua recomendação)
- Taxa de engajamento atual: {summary.avg_engagement_rate}% (tente superar isso)

Para cada roteiro, forneça:
1. Tipo de mídia recomendado (foto, vídeo, carrossel, reel)
2. Gancho (primeiras palavras que aparecem no feed — máx 125 caracteres)
3. Legenda completa (com emojis, CTAs e hashtags)
4. Roteiro visual/sequência de cenas (se for vídeo/reels/carrossel)
5. Horário recomendado para postagem
6. Por que esse conteúdo vai performar bem (baseado nos dados)

Responda como um array JSON com {count} objetos, cada um com as chaves:
tipo_midia, gancho, legenda, roteiro_visual, horario_recomendado, justificativa"""

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        return _parse_json_response(response.content[0].text)

    def analyze_content_strategy(self, summary: AccountSummary) -> str:
        """Return a strategic analysis and action plan in plain text."""
        context = _build_context(summary)

        prompt = f"""Analise a estratégia de conteúdo do Instagram com base nestes dados:

{context}

Forneça:
1. **Diagnóstico geral** — O que está funcionando e o que não está
2. **Pontos fortes** — Tipos de conteúdo e horários com melhor desempenho
3. **Oportunidades de melhoria** — Onde há potencial não explorado
4. **Plano de ação semanal** — Frequência e mix ideal de conteúdo
5. **Estratégia de hashtags** — Recomendações baseadas no nicho
6. **KPIs para monitorar** — Quais métricas acompanhar nas próximas semanas"""

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text


def _build_context(summary: AccountSummary) -> str:
    top = summary.top_posts[:5]
    top_posts_text = "\n".join(
        f"  - [{p.media_type}] {p.caption[:80]}... | "
        f"Engajamento: {p.engagement_rate}% | Curtidas: {p.likes} | "
        f"Comentários: {p.comments} | Saves: {p.saved}"
        for p in top
    )
    return f"""
Conta: @{summary.username}
Seguidores: {summary.followers:,}
Seguindo: {summary.following:,}
Total de posts: {summary.media_count}
Taxa média de engajamento: {summary.avg_engagement_rate}%
Média de curtidas: {summary.avg_likes}
Média de comentários: {summary.avg_comments}
Média de saves: {summary.avg_saves}
Tipo de mídia com melhor desempenho: {summary.best_media_type}
Melhor horário para postar: {summary.best_posting_hour}h

Top 5 posts por engajamento:
{top_posts_text}
""".strip()


def _parse_json_response(text: str) -> list[dict[str, Any]]:
    start = text.find("[")
    end = text.rfind("]") + 1
    if start == -1 or end == 0:
        return [{"raw_response": text}]
    try:
        return json.loads(text[start:end])
    except json.JSONDecodeError:
        return [{"raw_response": text}]
