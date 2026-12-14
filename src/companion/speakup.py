"""主動搭話：把生物鐘、日記、閘門串起來的決策流程。

流程：生物鐘允許 -> 組上下文（人設 + 日記記憶）-> 請模型產生一句話
-> 過發言閘門 -> 批准才送出，並寫回日記。

模型以 callable 注入，方便 Sunday 端接 LM Studio、測試端接假模型。
"""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .clock import ClockConfig, ClockState, can_act, record_action
from .diary import Diary
from .gate import Decision, Gate


@dataclass
class SpeakUpResult:
    acted: bool
    reason: str
    message: str | None = None
    decision: Decision | None = None


def try_speak_up(
    *,
    persona: str,
    diary: Diary,
    clock_state: ClockState,
    clock_cfg: ClockConfig,
    gate: Gate,
    generate: Callable[[str], tuple[str, int]],
    now: datetime | None = None,
) -> tuple[SpeakUpResult, ClockState]:
    """嘗試主動搭話一次。generate(prompt) 回傳 (訊息, 使用 token 數)。"""
    now = now or datetime.now()
    allowed, reason = can_act(clock_state, clock_cfg, now)
    if not allowed:
        return SpeakUpResult(False, reason), clock_state

    memory = diary.context_for_prompt()
    prompt = persona + ("\n\n" + memory if memory else "") + \
        "\n\n現在是主動搭話的時機，用一句話自然地開口，不要提及你是被排程觸發的。"
    message, tokens = generate(prompt)
    decision = gate.check(message)
    diary.log_event("speak_up", f"[{decision.value}] {message}", now)
    new_state = record_action(clock_state, now, tokens)
    return SpeakUpResult(True, "已產生訊息", message, decision), new_state
