"""Presence on Windows (class Presence): the lock screen and your last input decide whether you're at the
computer. Runs anywhere: the Windows calls are replaced by a fake probe, and the clock by test_bridge's."""
import json, os, unittest

from test_bridge import bridge, BridgeTest


class Probe:
    """Stands in for win_presence(): set .locked and .idle, Presence reads them."""
    def __init__(self): self.locked, self.idle = False, 0.0
    def __call__(self): return self.locked, self.idle


class PresenceTest(BridgeTest):
    """BridgeTest gives a clean temp home, the fake clock at noon (self.clock) and a buddy (self.b)."""
    def setUp(self):
        super().setUp()
        self.dev, self.sounds = self.b.dev, self.b.sounds
        self.probe = Probe()
        self.p = self.b.presence = bridge.Presence(self.b, probe=self.probe, start=False)

    def poll(self, advance=0):
        self.clock.advance(advance)
        self.p.poll(self.clock())

    def hook(self, ev, sid="a"):
        self.b.hook({"hook_event_name": ev, "session_id": sid, "cwd": "/x"})

    def test_locked_means_asleep_and_quiet(self):
        self.probe.locked = True
        self.poll(5)
        self.assertEqual(self.b.mood(), "night")
        self.assertIn("s night", self.dev.sent)
        self.assertFalse(self.b.sound("needs_you"))
        self.assertNotIn("needs_you", self.sounds.played)

    def test_locked_beats_claude_needing_you_but_the_counters_still_count(self):
        self.hook("PermissionRequest")
        self.probe.locked = True
        self.poll(5)
        self.assertEqual(self.b.mood(), "night")
        with self.b.lock:
            self.assertEqual(self.b.counts_locked(self.clock())["alert"], 1)
        self.probe.locked = False
        self.poll(5)
        self.assertEqual(self.b.mood(), "alert")

    def test_unlock_after_a_while_says_hello(self):
        self.probe.locked = True
        self.poll(5)
        self.probe.locked = False
        self.poll(bridge.HELLO_AFTER_AWAY + 1)
        self.assertIn("e hello", self.dev.sent)
        self.assertIn("hello", self.sounds.played)

    def test_the_hello_threshold_comes_from_config(self):
        with open(bridge.CONFIG_FILE, "w") as f: json.dump({"hello_after_min": 5}, f)
        self.addCleanup(lambda: os.path.exists(bridge.CONFIG_FILE) and os.remove(bridge.CONFIG_FILE))
        self.probe.locked = True
        self.poll(5)
        self.probe.locked = False
        self.poll(4 * 60)                                  # 4 min away: under the 5 configured
        self.assertNotIn("e hello", self.dev.sent)
        self.assertEqual(bridge.hello_after(), 300)

    def test_a_quick_lock_gets_no_hello(self):
        self.probe.locked = True
        self.poll(5)
        self.probe.locked = False
        self.poll(bridge.HELLO_AFTER_AWAY - 20)
        self.assertNotIn("e hello", self.dev.sent)

    def test_no_input_for_a_long_while_dozes_off_and_input_wakes_him(self):
        self.probe.idle = bridge.DOZE_AFTER + 1
        self.poll(5)
        self.assertEqual(self.b.mood(), "night")
        self.probe.idle = 2
        self.poll(5)
        self.assertEqual(self.b.mood(), "idle")
        self.assertIn("e hello", self.dev.sent)

    def test_dozing_never_hides_claude(self):
        self.hook("UserPromptSubmit")
        self.probe.idle = bridge.DOZE_AFTER + 1
        self.poll(5)
        self.assertEqual(self.b.mood(), "working")

    def test_away_means_no_fidgets(self):
        self.probe.idle = bridge.AWAY_AFTER + 1
        self.poll(5)
        self.assertTrue(self.p.away)
        self.assertFalse(self.p.dozing)
        self.b.next_fidget = 0
        self.b.sound_tick(self.clock())
        self.assertNotIn("fidget", self.sounds.played)

    def test_no_goodnight_for_a_daytime_doze(self):
        self.b.update()                                   # something other than night was sent first
        self.probe.idle = bridge.DOZE_AFTER + 1
        self.poll(5)
        self.assertEqual(self.b.sent_mood, "night")
        self.assertNotIn("goodnight", self.sounds.played)

    def test_status_reports_presence(self):
        self.probe.idle = 42
        self.poll(1)
        self.assertEqual(self.b.status()["presence"], {"locked": False, "idle_s": 42, "away": False, "dozing": False})

    def test_without_presence_nothing_changes(self):
        self.b.presence = None
        self.assertEqual(self.b.mood(), "idle")
        self.assertIsNone(self.b.status()["presence"])


if __name__ == "__main__":
    unittest.main()
