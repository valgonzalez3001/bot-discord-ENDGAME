# Docker deployment

The bot runs as a long-lived Discord client. It does not expose an HTTP port.

## Build

```bash
docker build -t discord-guia-bot .
```

## Run

Create a local `.env` from `.env.example` and fill in the real secrets. The `.env` file is intentionally excluded from the Docker image.

```bash
docker run -d \
  --name discord-guia-bot \
  --env-file .env \
  --restart unless-stopped \
  discord-guia-bot
```

## Run with Compose

```bash
docker compose up -d --build
docker compose logs -f
```

The Chroma databases and PDF data are copied into the image at build time. If you update the PDFs or regenerate `chroma_db*`, rebuild the image before redeploying.
