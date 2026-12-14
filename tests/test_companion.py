import sys
import tempfile
import unittest
from datetime import datetime, time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from companion import (ClockConfig, ClockState, Decision, Diary, Gate,
                       GateConfig, can_act, record_action, try_speak_up)


class ClockTest(unittest.TestCase):
    def setUp(self):
        self.cfg = ClockConfig()

    def test_quiet_hours_block(self):
        ok, reason = can_act(ClockState(day="2026-12-15"), self.cfg,
                             datetime(2026, 12, 15, 2, 0))
        self.assertFalse(ok)
        self.assertEqual(reason, "安靜時段")

    def test_daytime_allowed(self):
        ok, _ = can_act(ClockState(day="2026-12-15"), self.cfg,
                        datetime(2026, 12, 15, 14, 0))
        self.assertTrue(ok)

    def test_min_interval(self):
        state = ClockState(last_action_at=datetime(2026, 12, 15, 13, 30),
                           day="2026-12-15")
        ok, _ = can_act(state, self.cfg, datetime(2026, 12, 15, 14, 0))
        self.assertFalse(ok)

    def test_daily_caps_and_rollover(self):
        state = ClockState(actions_today=6, day="2026-12-15")
        ok, _ = can_act(state, self.cfg, datetime(2026, 12, 15, 14, 0))
        self.assertFalse(ok)
        ok, _ = can_act(state, self.cfg, datetime(2026, 12, 16, 14, 0))
        self.assertTrue(ok)  # 跨日重置

    def test_record_action(self):
        state = record_action(ClockState(day="2026-12-15"),
                              datetime(2026, 12, 15, 14, 0), 1500)
        self.assertEqual(state.actions_today, 1)
        self.assertEqual(state.tokens_today, 1500)


class DiaryTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            diary = Diary(Path(tmp) / "diary.jsonl")
            diary.save_fact("主人喜歡簡短回答")
            diary.log_event("chat", "聊了坦克競技場",
                            datetime(2026, 12, 15, 1, 0))
            diary.save_summary("2026-12-15", "今天做了坦克競技場空間")
            self.assertEqual(diary.facts(), ["主人喜歡簡短回答"])
            self.assertEqual(len(diary.events_on("2026-12-15")), 1)
            ctx = diary.context_for_prompt()
            self.assertIn("簡短回答", ctx)
            self.assertIn("坦克競技場", ctx)


class GateTest(unittest.TestCase):
    def test_default_needs_review(self):
        gate = Gate()
        self.assertEqual(gate.check("你好"), Decision.NEEDS_REVIEW)
        self.assertEqual(gate.approve_next(), "你好")

    def test_blocked_keyword(self):
        gate = Gate(GateConfig(auto_approve=True, blocked_keywords=("密碼",)))
        self.assertEqual(gate.check("你的密碼是"), Decision.BLOCKED)

    def test_auto_cap(self):
        gate = Gate(GateConfig(auto_approve=True, max_auto_per_day=2))
        self.assertEqual(gate.check("a"), Decision.APPROVED)
        self.assertEqual(gate.check("b"), Decision.APPROVED)
        self.assertEqual(gate.check("c"), Decision.NEEDS_REVIEW)


class SpeakUpTest(unittest.TestCase):
    def test_full_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            diary = Diary(Path(tmp) / "diary.jsonl")
            diary.save_fact("主人養了一隻非洲灰鸚鵡")
            seen = {}

            def fake_generate(prompt):
                seen["prompt"] = prompt
                return "鸚鵡今天乖嗎？", 800

            result, state = try_speak_up(
                persona="你是 Sunday。",
                diary=diary,
                clock_state=ClockState(day="2026-12-15"),
                clock_cfg=ClockConfig(),
                gate=Gate(),
                generate=fake_generate,
                now=datetime(2026, 12, 15, 14, 0),
            )
            self.assertTrue(result.acted)
            self.assertEqual(result.decision, Decision.NEEDS_REVIEW)
            self.assertIn("非洲灰鸚鵡", seen["prompt"])
            self.assertEqual(state.tokens_today, 800)
            self.assertEqual(len(diary.events_on("2026-12-15")), 1)

    def test_quiet_hours_no_generate(self):
        with tempfile.TemporaryDirectory() as tmp:
            def boom(prompt):
                raise AssertionError("安靜時段不該呼叫模型")

            result, _ = try_speak_up(
                persona="你是 Sunday。",
                diary=Diary(Path(tmp) / "diary.jsonl"),
                clock_state=ClockState(day="2026-12-15"),
                clock_cfg=ClockConfig(),
                gate=Gate(),
                generate=boom,
                now=datetime(2026, 12, 15, 3, 0),
            )
            self.assertFalse(result.acted)


if __name__ == "__main__":
    unittest.main()
