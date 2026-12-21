"""에이전트 루프 (FC1). 직접 구현한 while 루프:

  LLM 호출 → 도구 호출이면 실행하고 결과를 대화에 붙여 다시 LLM → respond(blocks)면 화면으로 흘려보내고 끝.
  최대 반복(기본 10회)을 넘기면 오류.

이벤트를 yield하는 async generator라서, 서비스는 `async for evt in run_agent(...)`로 받아 SSE로 보낸다.
(프론트로 치면 lib/sse.ts의 async generator를 서버 쪽에서 만드는 것)
"""
import asyncio
from collections.abc import AsyncIterator

from app.agent.respond import RESPOND, RESPOND_SPEC, find_urls, parse_blocks
from dataclasses import dataclass

from app.llm.base import ChatMessage, LLMClient, LLMError, ToolCall
from app.schemas.blocks import Block, TextBlock
from app.schemas.events import AgentEvent, BrowserProgress, BlockEvent, ErrorEvent, TextDelta, ToolResult, ToolStart
from app.tools.registry import ToolRegistry


@dataclass
class PendingApproval:
    """루프가 멈췄다는 내부 신호 (SSE로 나가지 않음). 서비스가 승인 요청을 저장하고 카드를 보낸다.
    context = 멈춘 시점의 LLM 대화 (마지막이 이 도구 호출) → 승인 뒤 결과를 붙여 이어서 실행."""
    call: ToolCall
    input_summary: str
    context: list[ChatMessage]


async def run_agent(
    history: list[ChatMessage],
    llm: LLMClient,
    tools: ToolRegistry,
    stop: asyncio.Event,
    *,
    max_iterations: int = 10,
    stream_delay: float = 0.0,
) -> AsyncIterator[AgentEvent | PendingApproval]:
    messages = list(history)
    specs = [*tools.specs(), RESPOND_SPEC]
    # 링크로 써도 되는 URL: 사용자 말 + 도구 결과에 나온 것
    seen_urls: set[str] = set()
    attached: list = []  # 도구가 만든 카드 (F12 페이지) → 최종 블록 뒤에 붙인다
    for m in history:
        if m["role"] == "user":
            seen_urls |= find_urls(m.get("content", ""))

    for _ in range(max_iterations):
        if stop.is_set():
            return
        try:
            resp = await llm.complete(messages, specs)
        except LLMError as e:
            yield ErrorEvent(code=e.code, message=e.message, retryable=e.retryable)
            return

        # 1) 글로만 답한 경우 → text 블록 하나로 취급
        if not resp.tool_calls:
            async for evt in _emit_blocks([TextBlock(text=resp.text or ""), *attached], stop, stream_delay):
                yield evt
            return

        # 2) respond(blocks) → 검증 후 화면으로
        final = next((c for c in resp.tool_calls if c.name == RESPOND), None)
        if final:
            blocks, err = parse_blocks(final.input.get("blocks"), seen_urls)
            if blocks:
                async for evt in _emit_blocks([*blocks, *attached], stop, stream_delay):
                    yield evt
                return
            # 형식이 틀리면 LLM에게 알려주고 한 번 더 (화면엔 안 보임)
            messages.append({"role": "assistant", "tool_calls": [final]})
            messages.append({"role": "tool", "tool_call_id": final.id, "name": RESPOND, "content": err, "is_error": True})
            continue

        # 2.5) 사람 승인이 필요한 도구 → 그 호출 하나만 남기고 멈춘다 (F6)
        gated = next((c for c in resp.tool_calls if tools.requires_approval(c.name)), None)
        if gated:
            messages.append({"role": "assistant", "tool_calls": [gated]})
            yield PendingApproval(gated, tools.summarize(gated.name, gated.input), messages)
            return

        # 3) 일반 도구 호출 → 실행 → 결과를 대화에 붙이고 다시 LLM
        messages.append({"role": "assistant", "tool_calls": resp.tool_calls})
        for call in resp.tool_calls:
            if stop.is_set():
                return
            yield ToolStart(id=call.id, name=call.name, input_summary=tools.summarize(call.name, call.input))
            ok, out = await tools.run(call.name, call.input)
            for ev in out.events:
                yield ev.model_copy(update={"id": call.id})
            yield ToolResult(id=call.id, status="success" if ok else "error", summary=out.summary)
            messages.append({
                "role": "tool", "tool_call_id": call.id, "name": call.name,
                "content": out.content, "is_error": not ok,
            })
            if ok:
                seen_urls |= find_urls(out.content)
                attached.extend(out.blocks)

    yield ErrorEvent(code="MAX_ITERATIONS", message="답을 만드는 단계가 너무 길어져 멈췄어요.", retryable=True)


async def _emit_blocks(blocks: list, stop: asyncio.Event, delay: float) -> AsyncIterator[AgentEvent]:
    """text는 조금씩(text_delta), 나머지는 통째로(block). block_index는 0부터."""
    for idx, block in enumerate(blocks):
        if stop.is_set():
            return
        if isinstance(block, TextBlock):
            for i in range(0, len(block.text), 3):
                if stop.is_set():
                    return
                yield TextDelta(block_index=idx, text=block.text[i : i + 3])
                if delay:
                    await asyncio.sleep(delay)
        else:
            yield BlockEvent(block_index=idx, block=block)
