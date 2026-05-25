# Discord Guide Bot

Discord bot with RAG support for answering questions from PDF guides indexed into Chroma vector databases. It uses OpenAI for embeddings and answer generation, and can send email notifications when a question remains unresolved.

## Features

- Answers in Discord channels configured through environment variables.
- Uses multiple knowledge bases:
  - Spanish best practices guide.
  - English best practices guide.
  - ENDGAME ER1 Click Trap.
  - ENDGAME ER2 Echo.
- Detects the response language in the English channel for English, Finnish, and Serbian.
- Splits long answers to respect Discord message limits.
- Can run locally with Python or be deployed with Docker.

## Project Structure

```text
bot.py             # Discord client and main flow
rag.py             # Chroma retrieval + prompts + OpenAI call
ingest.py          # Chroma database generation from PDFs
email_utils.py     # Email notifications for unresolved questions
data/              # Source PDFs
chroma_db*/        # Persisted vector databases
Dockerfile         # Bot Docker image
docker-compose.yml # Docker Compose service
.env.example       # Configuration template
```

## Requirements

- Python 3.12 or compatible.
- A Discord application/bot with a token.
- An OpenAI API key.
- Docker Desktop if deploying in a container.

## Configuration

Create a `.env` file from `.env.example` and fill in the real values:

```bash
cp .env.example .env
```

Main variables:

```env
DISCORD_TOKEN=
OPENAI_API_KEY=

GUIDE_CHANNEL_ID=
GUIDE_CHANNEL_ID_ES=
GUIDE_CHANNEL_ID_EN=
ER1_CLICK_TRAP_CHANNEL_ID=
ER2_ECHO_CHANNEL_ID=

OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBED_MODEL=text-embedding-3-small
```

The `.env` file contains secrets and must not be committed to the repository.

## Local Run

Create a virtual environment and install dependencies:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Start the bot:

```bash
python bot.py
```

## Generate Chroma Databases

The `chroma_db*` databases may already be included in the project. If you update the PDFs or want to regenerate them:

```bash
python ingest.py --lang es --reset
python ingest.py --lang en --reset
python ingest.py --lang er1_click_trap --reset
python ingest.py --lang er2_echo --reset
```

You can also provide explicit paths:

```bash
python ingest.py --lang es --pdf data/guia_buenas_practicas.pdf --db chroma_db --reset
```

## Docker Deployment

Build the image:

```bash
docker build -t discord-guia-bot .
```

Run the container:

```bash
docker run -d \
  --name discord-guia-bot \
  --env-file .env \
  --restart unless-stopped \
  discord-guia-bot
```

With Docker Compose:

```bash
docker compose up -d --build
docker compose logs -f
```

The bot does not expose an HTTP port; it connects to Discord as an outbound client. PDFs and Chroma databases are copied into the image during the build, so rebuild the image after updating them.

## Operations

View logs:

```bash
docker compose logs -f
```

Stop the service:

```bash
docker compose down
```

Rebuild after changes:

```bash
docker compose up -d --build
```

## Email Notifications

To send notifications when a question remains unresolved, configure:

```env
GMAIL_USER=
GMAIL_APP_PASSWORD=
OWNER_EMAIL=
```

`GMAIL_APP_PASSWORD` must be a Gmail app password, not the normal account password.

## Security Notes

- Do not commit `.env`, Discord tokens, OpenAI keys, or Gmail passwords.
- Check the bot permissions in Discord and enable `MESSAGE CONTENT INTENT` if the bot needs to read messages.
- If you share logs, avoid including output from commands that expand environment variables containing secrets.
