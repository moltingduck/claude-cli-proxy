"""Claude CLI execution via async subprocess with direct stdin/stdout."""

import asyncio
import json
import logging
import os
import uuid

logger = logging.getLogger(__name__)


def _build_claude_args(
    model: str | None = None,
    system_prompt: str | None = None,
) -> list[str]:
    """Build the claude CLI argument list."""
    args = [
        "claude",
        "-p",
        "--output-format", "json",
        "--dangerously-skip-permissions",
    ]
    if model:
        args.extend(["--model", model])
    if system_prompt:
        args.extend(["--system-prompt", system_prompt])
    return args


async def run_claude_sync(
    prompt: str,
    model: str | None = None,
    system_prompt: str | None = None,
    request_id: str | None = None,
) -> tuple[str, dict]:
    """Run claude and return (text, usage)."""
    request_id = request_id or uuid.uuid4().hex
    args = _build_claude_args(model, system_prompt)

    env = os.environ.copy()
    env.pop("CLAUDECODE", None)

    logger.info("Request %s: model=%s", request_id[:8], model)

    proc = await asyncio.create_subprocess_exec(
        *args,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=env,
    )

    proc.stdin.write(prompt.encode())
    await proc.stdin.drain()
    proc.stdin.close()
    await proc.stdin.wait_closed()

    stdout = await proc.communicate()
    raw = stdout[0].decode().strip()

    await proc.wait()
    if proc.returncode != 0:
        logger.error("Request %s: claude exited %d", request_id[:8], proc.returncode)
        return "", {}

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("Request %s: invalid JSON response", request_id[:8])
        return raw, {}

    text = data.get("result", "")
    usage_raw = data.get("usage", {})
    usage = {}
    if usage_raw:
        usage = {
            "prompt_tokens": usage_raw.get("input_tokens", 0),
            "completion_tokens": usage_raw.get("output_tokens", 0),
            "total_tokens": usage_raw.get("input_tokens", 0)
            + usage_raw.get("output_tokens", 0),
        }

    return text, usage
