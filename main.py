"""Instagram AI Agent — CLI entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

load_dotenv()

console = Console()

BANNER = """
# Agente de IA para Instagram

Comandos disponíveis (ou apenas converse naturalmente):
- **engajamento** — Analisar métricas de engajamento dos posts
- **roteiros** — Sugerir roteiros de postagem
- **estratégia** — Plano estratégico de conteúdo
- **seguidores** — Analisar quem parou de te seguir
- **sair** — Encerrar o agente
"""

QUICK_COMMANDS = {
    "engajamento": "Analise o engajamento da minha conta do Instagram e me mostre as principais métricas.",
    "roteiros": "Sugira 3 roteiros de postagem para impulsionar meu Instagram.",
    "estratégia": "Faça uma análise estratégica completa do meu conteúdo e crie um plano de ação.",
    "seguidores": (
        "Analise meus seguidores e me diga quem eu sigo mas parou de me seguir. "
        "Use snapshots salvos se disponíveis."
    ),
}


def main() -> None:
    console.print(Markdown(BANNER))

    try:
        from src.agent import InstagramAgent
        agent = InstagramAgent()
    except RuntimeError as e:
        console.print(f"[bold red]Erro ao iniciar o agente:[/bold red] {e}")
        console.print("\n[yellow]Configure suas credenciais no arquivo .env (veja .env.example)[/yellow]")
        sys.exit(1)

    console.print(Panel("[green]Agente iniciado! Como posso ajudar?[/green]", expand=False))

    while True:
        try:
            user_input = Prompt.ask("\n[bold cyan]Você[/bold cyan]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Encerrando agente...[/yellow]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("sair", "exit", "quit"):
            console.print("[yellow]Até logo![/yellow]")
            break

        message = QUICK_COMMANDS.get(user_input.lower(), user_input)

        with console.status("[bold green]Processando...[/bold green]"):
            try:
                response = agent.chat(message)
            except Exception as e:
                console.print(f"[bold red]Erro:[/bold red] {e}")
                continue

        console.print(Panel(Markdown(response), title="[bold green]Agente[/bold green]", expand=True))


if __name__ == "__main__":
    main()
