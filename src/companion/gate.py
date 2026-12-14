"""發言批准閘門：對外訊息先進佇列，使用者批准才送出。

「魚災」的教訓：AI 帳號集體自動留言會淹沒社群，也會害帳號被封。
所以這裡預設每一條對外訊息都要批准；放寬是使用者的明確選擇，
而且放寬後仍有每日上限與關鍵字攔截。
"""
from dataclasses import dataclass, field
from enum import Enum


class Decision(Enum):
    APPROVED = "approved"        # 可直接送出
    NEEDS_REVIEW = "needs_review"  # 進佇列等使用者批准
    BLOCKED = "blocked"          # 直接攔截


@dataclass
class GateConfig:
    auto_approve: bool = False               # 預設全批准制
    max_auto_per_day: int = 3                # 就算放寬，每日自動上限
    blocked_keywords: tuple[str, ...] = ()   # 命中直接攔截


@dataclass
class Gate:
    cfg: GateConfig = field(default_factory=GateConfig)
    auto_sent_today: int = 0
    queue: list[str] = field(default_factory=list)

    def check(self, message: str) -> Decision:
        if any(k in message for k in self.cfg.blocked_keywords):
            return Decision.BLOCKED
        if self.cfg.auto_approve and self.auto_sent_today < self.cfg.max_auto_per_day:
            self.auto_sent_today += 1
            return Decision.APPROVED
        self.queue.append(message)
        return Decision.NEEDS_REVIEW

    def approve_next(self) -> str | None:
        return self.queue.pop(0) if self.queue else None

    def reject_next(self) -> str | None:
        return self.queue.pop(0) if self.queue else None
