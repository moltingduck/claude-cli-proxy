"""FastAPI server exposing OpenAI-compatible API that proxies to Claude CLI."""

import logging
import uuid

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from claude_cli_proxy.claude_runner import run_claude_sync
from claude_cli_proxy.models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionStreamChunk,
    Choice,
    ChoiceMessage,
    DeltaContent,
    StreamChoice,
    Usage,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Claude CLI Proxy", version="0.1.0")

AVAILABLE_MODELS = [
    {"id": "sonnet", "object": "model", "owned_by": "anthropic"},
    {"id": "claude-sonnet-4-20250514", "object": "model", "owned_by": "anthropic"},
    {"id": "opus", "object": "model", "owned_by": "anthropic"},
    {"id": "claude-opus-4-20250514", "object": "model", "owned_by": "anthropic"},
    {"id": "haiku", "object": "model", "owned_by": "anthropic"},
    {"id": "claude-haiku-4-5-20251001", "object": "model", "owned_by": "anthropic"},
]


@app.on_event("startup")
async def startup():
    logger.info("Claude CLI Proxy ready")


@app.get("/")
async def health():
    return {"status": "ok", "service": "claude-cli-proxy"}


@app.get("/v1/models")
async def list_models():
    return {"object": "list", "data": AVAILABLE_MODELS}


def _extract_text(content) -> str:
    """Extract plain text from message content (string or list of parts)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
        return "".join(parts)
    return str(content)


def _format_messages(messages: list) -> tuple[str | None, str]:
    """Extract system prompt and format conversation into a prompt string."""
    system_prompt = None
    conversation_parts = []

    for msg in messages:
        text = _extract_text(msg.content)
        if msg.role == "system":
            system_prompt = text
        elif msg.role == "user":
            conversation_parts.append(f"Human: {text}")
        elif msg.role == "assistant":
            conversation_parts.append(f"Assistant: {text}")

    prompt = "\n\n".join(conversation_parts)
    return system_prompt, prompt


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, raw_request: Request):
    request_id = uuid.uuid4().hex
    logger.info(
        "Request %s: model=%s stream=%s messages=%d",
        request_id[:8],
        request.model,
        request.stream,
        len(request.messages),
    )

    system_prompt, prompt = _format_messages(request.messages)

    if request.stream:
        return StreamingResponse(
            _stream_response(request_id, request.model, prompt, system_prompt),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )

    text, usage_data = await run_claude_sync(
        prompt=prompt,
        model=request.model,
        system_prompt=system_prompt,
        request_id=request_id,
    )

    response = ChatCompletionResponse(
        id=f"chatcmpl-{request_id}",
        model=request.model,
        choices=[
            Choice(
                message=ChoiceMessage(content=text),
                finish_reason="stop",
            )
        ],
        usage=Usage(**usage_data) if usage_data else Usage(),
    )
    return response


async def _stream_response(
    request_id: str,
    model: str,
    prompt: str,
    system_prompt: str | None,
):
    """Stream Claude response as standard OpenAI-compatible SSE events."""
    chat_id = f"chatcmpl-{request_id}"

    text, _ = await run_claude_sync(
        prompt=prompt,
        model=model,
        system_prompt=system_prompt,
        request_id=request_id,
    )

    # 1. Role chunk
    chunk = ChatCompletionStreamChunk(
        id=chat_id,
        model=model,
        choices=[StreamChoice(delta=DeltaContent(role="assistant"))],
    )
    yield f"data: {chunk.model_dump_json()}\n\n"

    # 2. Content chunk
    chunk = ChatCompletionStreamChunk(
        id=chat_id,
        model=model,
        choices=[StreamChoice(delta=DeltaContent(content=text))],
    )
    yield f"data: {chunk.model_dump_json()}\n\n"

    # 3. Stop chunk
    chunk = ChatCompletionStreamChunk(
        id=chat_id,
        model=model,
        choices=[StreamChoice(delta=DeltaContent(), finish_reason="stop")],
    )
    yield f"data: {chunk.model_dump_json()}\n\n"

    # 4. Done
    yield "data: [DONE]\n\n"


def main():
    """Entry point for the claude-proxy command."""
    import os

    host = os.environ.get("CLAUDE_PROXY_HOST", "0.0.0.0")
    port = int(os.environ.get("CLAUDE_PROXY_PORT", "8082"))
    logger.info("Starting Claude CLI Proxy on %s:%d", host, port)
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
