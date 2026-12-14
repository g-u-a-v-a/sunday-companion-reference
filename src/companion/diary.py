"""日記記憶：append-only 的事件日誌 + 每日摘要。

桌寵社群的教訓是「缺了記憶，第二天就失憶」。這裡的設計：
- 事件只追加、不修改（JSONL），方便稽核與備份
- 每日摘要由呼叫端（模型）產生後存回，之後只讀摘要不重讀全文，省 token
- 重要事實另外存 facts，與流水帳分開，避免被摘要洗掉
"""
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class Diary:
    path: Path

    def _append(self, record: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_event(self, kind: str, text: str, now: datetime | None = None) -> None:
        now = now or datetime.now()
        self._append({"type": "event", "kind": kind, "text": text,
                      "at": now.isoformat(timespec="seconds")})

    def save_summary(self, day: str, summary: str) -> None:
        self._append({"type": "summary", "day": day, "text": summary})

    def save_fact(self, fact: str) -> None:
        self._append({"type": "fact", "text": fact})

    def _records(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
        return out

    def facts(self) -> list[str]:
        return [r["text"] for r in self._records() if r["type"] == "fact"]

    def latest_summary(self) -> str | None:
        summaries = [r for r in self._records() if r["type"] == "summary"]
        return summaries[-1]["text"] if summaries else None

    def events_on(self, day: str) -> list[dict]:
        return [r for r in self._records()
                if r["type"] == "event" and r["at"].startswith(day)]

    def context_for_prompt(self, max_chars: int = 2000) -> str:
        """組裝要塞進模型上下文的記憶：事實優先，其次最新摘要。"""
        parts = []
        facts = self.facts()
        if facts:
            parts.append("重要事實：\n" + "\n".join(f"- {f}" for f in facts))
        summary = self.latest_summary()
        if summary:
            parts.append("最近摘要：\n" + summary)
        text = "\n\n".join(parts)
        return text[-max_chars:] if len(text) > max_chars else text
