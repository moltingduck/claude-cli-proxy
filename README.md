# Claude CLI Proxy

OpenAI-compatible API server that proxies requests to the `claude` CLI. Each request runs in its own tmux window so you can attach and watch.

```
Client (Cursor, etc.)
  │  POST /v1/chat/completions
  ▼
FastAPI Server
  │  Convert messages → prompt, launch claude in tmux
  ▼
tmux session "claude-proxy"
  ├── Window 0: server logs
  ├── Window 1: request abc123
  ├── Window 2: request def456
  └── ...
  ▼
FastAPI Server
  │  Parse claude JSONL → OpenAI response
  ▼
Client
```

## Prerequisites

- [uv](https://docs.astral.sh/uv/) — Python package manager
- [tmux](https://github.com/tmux/tmux) — terminal multiplexer
- [Claude CLI](https://docs.anthropic.com/en/docs/claude-code) — `claude` command available in PATH

## Installation

```bash
git clone <repo-url>
cd claude-cli-proxy
uv sync
```

## Usage

Start the server:

```bash
uv run claude-proxy
```

The server starts on `0.0.0.0:8082` by default. Configure with environment variables:

```bash
CLAUDE_PROXY_HOST=127.0.0.1 CLAUDE_PROXY_PORT=9000 uv run claude-proxy
```

### Watch requests in tmux

```bash
tmux attach -t claude-proxy
```

### API Endpoints

**List models:**
```bash
curl http://localhost:8082/v1/models
```

**Chat completion:**
```bash
curl http://localhost:8082/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "sonnet",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

**Streaming:**
```bash
curl http://localhost:8082/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "sonnet",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

### Configure as OpenAI-compatible endpoint

Point your client (Cursor, Continue, etc.) to:
- **Base URL:** `http://localhost:8082/v1`
- **Model:** `sonnet`, `opus`, `haiku`, or any Claude model ID
- **API Key:** any value (not validated)

### Configure on OpenClaw

Add a custom provider in `~/.openclaw/openclaw.json`:

```json5
{
  "models": {
    "mode": "merge",
    "providers": {
      "claude-proxy": {
        "baseUrl": "http://localhost:8082/v1",
        "apiKey": "no-key-needed",
        "api": "openai-completions",
        "models": [
          {
            "id": "sonnet",
            "name": "Claude Sonnet (via CLI)",
            "reasoning": false,
            "input": ["text"],
            "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
            "contextWindow": 200000,
            "maxTokens": 16000
          },
          {
            "id": "opus",
            "name": "Claude Opus (via CLI)",
            "reasoning": false,
            "input": ["text"],
            "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
            "contextWindow": 200000,
            "maxTokens": 16000
          },
          {
            "id": "haiku",
            "name": "Claude Haiku (via CLI)",
            "reasoning": false,
            "input": ["text"],
            "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
            "contextWindow": 200000,
            "maxTokens": 16000
          }
        ]
      }
    }
  },
  "agents": {
    "defaults": {
      "model": {
        "primary": "claude-proxy/sonnet"
      }
    }
  }
}
```

Then verify with:

```bash
openclaw doctor
```

Use models with the `claude-proxy/` prefix (e.g. `claude-proxy/sonnet`, `claude-proxy/opus`).
