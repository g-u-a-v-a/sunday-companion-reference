"""最小示範：假模型 + 批准佇列，跑一次主動搭話流程。"""
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from companion import (ClockConfig, ClockState, Diary, Gate, try_speak_up)

with tempfile.TemporaryDirectory() as tmp:
    diary = Diary(Path(tmp) / "diary.jsonl")
    diary.save_fact("主人喜歡簡短回答")
    gate = Gate()
    result, state = try_speak_up(
        persona="你是 Sunday，冷靜、精準、彙報式。",
        diary=diary,
        clock_state=ClockState(day="2026-12-15"),
        clock_cfg=ClockConfig(),
        gate=gate,
        generate=lambda prompt: ("Master，下午好。今天的待辦都完成了。", 620),
        now=datetime(2026, 12, 15, 14, 0),
    )
    print("結果:", result)
    print("待批准佇列:", gate.queue)
    print("批准送出:", gate.approve_next())
    print("今日已用 token:", state.tokens_today)
