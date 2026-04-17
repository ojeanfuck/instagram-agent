# Agente de IA para Instagram

Agente inteligente que analisa o engajamento do seu Instagram, sugere roteiros de postagem e identifica quem parou de te seguir.

## Funcionalidades

| Funcionalidade | Descrição |
|---|---|
| **Análise de Engajamento** | Taxa de engajamento por post, melhores horários, tipos de conteúdo que mais performam |
| **Sugestão de Roteiros** | Roteiros completos com gancho, legenda, hashtags e roteiro visual gerados por IA |
| **Estratégia de Conteúdo** | Diagnóstico, plano de ação semanal e KPIs para acompanhar |
| **Rastreamento de Seguidores** | Identifica quem você segue mas parou de te seguir |

## Pré-requisitos

- Python 3.11+
- Conta no Instagram Business ou Creator (para a API)
- Chave da API da Anthropic
- Token de acesso do Instagram Graph API

## Instalação

```bash
pip install -r requirements.txt
cp .env.example .env
# Edite o .env com suas credenciais
```

## Configuração

### 1. Credenciais da API do Instagram

Acesse o [Meta for Developers](https://developers.facebook.com/) e:

1. Crie um app do tipo **Business**
2. Adicione o produto **Instagram Graph API**
3. Conecte sua conta Business/Creator do Instagram
4. Gere um **Long-lived Access Token** (válido por 60 dias)
5. Obtenha seu **Instagram User ID** via `GET /me?fields=id`

Configure no `.env`:
```
INSTAGRAM_ACCESS_TOKEN=seu_token_aqui
INSTAGRAM_USER_ID=seu_user_id_aqui
```

### 2. Chave da API da Anthropic

Acesse [console.anthropic.com](https://console.anthropic.com) e gere uma chave de API.

```
ANTHROPIC_API_KEY=sua_chave_aqui
```

## Uso

```bash
python main.py
```

### Comandos rápidos no chat:

| Comando | Ação |
|---|---|
| `engajamento` | Analisa métricas dos posts recentes |
| `roteiros` | Sugere 3 roteiros de postagem |
| `estratégia` | Plano estratégico completo |
| `seguidores` | Analisa unfollowers |
| `sair` | Encerra o agente |

Ou converse naturalmente, por exemplo:
- *"Quais são meus posts com mais engajamento?"*
- *"Crie 2 roteiros sobre fitness no estilo motivacional"*
- *"Quem eu sigo mas não me segue de volta?"*

## Análise de Seguidores (exportação de dados)

Como a API do Instagram não expõe listas de seguidores, use a exportação de dados:

1. No Instagram: **Configurações → Sua atividade → Baixar suas informações**
2. Selecione **JSON** como formato e solicite o download
3. Após receber o e-mail, extraia o ZIP
4. Os arquivos ficam em `connections/followers_and_following/`

Depois, diga ao agente:
> *"Analise meus seguidores usando os arquivos `/caminho/followers_1.json` e `/caminho/following.json`"*

## Estrutura do Projeto

```
instagram-agent/
├── src/
│   ├── agent.py              # Orquestrador do agente (agentic loop)
│   ├── instagram_client.py   # Cliente da Instagram Graph API
│   ├── engagement_analyzer.py # Análise de métricas de engajamento
│   ├── content_suggester.py  # Gerador de roteiros com Claude
│   └── follower_tracker.py   # Rastreamento de seguidores/unfollowers
├── data/                     # Snapshots de seguidores (gerados automaticamente)
├── main.py                   # CLI interativa
├── requirements.txt
└── .env.example
```

## Limitações da API do Instagram

- **Seguidores**: A API não expõe listas de seguidores — use a exportação de dados
- **Insights**: Disponíveis apenas para contas Business/Creator
- **Histórico**: A API retorna no máximo os últimos 100 posts
- **Token**: O access token expira em 60 dias — renove periodicamente
