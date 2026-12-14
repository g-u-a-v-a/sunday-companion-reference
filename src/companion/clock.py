"""生物鐘排程：決定助手什麼時候可以主動行動。

設計原則（借鑑桌寵社群的經驗，但為原創實作）：
- 安靜時段絕不主動搭話
- 每日主動次數與 token 預算都有硬上限
- 兩次主動行動之間有最小間隔
- 所有判斷都是純函式，方便移植到 Sunday 的 C# 並寫單元測試
"""
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta


@dataclass
class ClockConfig:
    quiet_start: time = time(23, 0)      # 安靜時段開始
    quiet_end: time = time(8, 0)         # 安靜時段結束
    min_interval: timedelta = timedelta(minutes=90)   # 兩次主動行動最小間隔
    max_actions_per_day: int = 6         # 每日主動行動上限
    daily_token_budget: int = 200_000    # 每日 token 預算（口糧上限）


@dataclass
class ClockState:
    last_action_at: datetime | None = None
    actions_today: int = 0
    tokens_today: int = 0
    day: str = ""                        # YYYY-MM-DD，跨日自動重置計數


def _in_quiet_hours(now: datetime, cfg: ClockConfig) -> bool:
    t = now.time()
    if cfg.quiet_start <= cfg.quiet_end:
        return cfg.quiet_start <= t < cfg.quiet_end
    return t >= cfg.quiet_start or t < cfg.quiet_end  # 跨午夜


def roll_day(state: ClockState, now: datetime) -> ClockState:
    today = now.strftime("%Y-%m-%d")
    if state.day != today:
        return ClockState(last_action_at=state.last_action_at, day=today)
    return state


def can_act(state: ClockState, cfg: ClockConfig, now: datetime) -> tuple[bool, str]:
    """回傳 (是否可主動行動, 原因)。原因供日誌與 UI 顯示。"""
    state = roll_day(state, now)
    if _in_quiet_hours(now, cfg):
        return False, "安靜時段"
    if state.actions_today >= cfg.max_actions_per_day:
        return False, "已達每日主動次數上限"
    if state.tokens_today >= cfg.daily_token_budget:
        return False, "已達每日 token 預算"
    if state.last_action_at and now - state.last_action_at < cfg.min_interval:
        return False, "距上次主動行動太近"
    return True, "可以行動"


def record_action(state: ClockState, now: datetime, tokens_used: int) -> ClockState:
    state = roll_day(state, now)
    return ClockState(
        last_action_at=now,
        actions_today=state.actions_today + 1,
        tokens_today=state.tokens_today + max(0, tokens_used),
        day=state.day,
    )
