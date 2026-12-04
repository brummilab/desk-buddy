"""Windows notifications (class ToastWatch): new mail in the new Outlook and Teams messages and calls.
Runs anywhere: the notification store is replaced by fake rows, built like the real ones (the shape was read
from a real Windows 11 laptop with every text masked)."""
import json, os, unittest

from test_bridge import bridge, BridgeTest

OUTLOOK = "Microsoft.OutlookForWindows_8wekyb3d8bbwe!Microsoft.OutlookforWindows"
TEAMS = "MSTeams_8wekyb3d8bbwe!MSTeams"


def mail(sender="Max Muster", subject="Hello", sender_param=None, scenario=""):
    sp = sender_param if sender_param is not None else sender
    sc = f' scenario="{scenario}"' if scenario else ""
    return (f'<toast activationType="foreground"{sc} launch="abc123&amp;buttonId=empty&amp;msg456&amp;sender={sp}&amp;upn=me@example.org">'
            f'<visual><binding template="ToastGeneric"><text>{sender}</text><text>{subject}</text><text>Preview text</text>'
            f'<image src="x.png" placement="appLogoOverride" hint-crop="circle"/></binding></visual>'
            f'<audio src="ms-winsoundevent:Notification.Mail"/></toast>').encode("utf-8")


def teams(sender="Erika Beispiel", scenario=""):
    sc = f' scenario="{scenario}"' if scenario else ""
    return (f'<toast{sc}><visual><binding template="ToastGeneric"><text>{sender}</text><text>Hi</text>'
            f'</binding></visual></toast>').encode("utf-8")


class Classify(unittest.TestCase):
    def test_outlook_mail_from_anyone_is_a_plane(self):
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, mail(), []), ("outlook", "plane"))

    def test_vip_by_sender_line_or_launch_sender(self):
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, mail(sender="Anna Chefin"), ["anna chefin"]), ("outlook", "vip"))
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, mail(sender="Re: x", sender_param="Chefin%2C%20Anna"), ["chefin"]), ("outlook", "vip"))

    def test_vip_named_only_in_the_subject_is_not_a_vip(self):
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, mail(subject="Anna Chefin says hi"), ["anna chefin"]), ("outlook", "plane"))

    def test_teams_message_and_call(self):
        self.assertEqual(bridge.ToastWatch.classify(TEAMS, teams(), []), ("teams", "plane"))
        self.assertEqual(bridge.ToastWatch.classify(TEAMS, teams(scenario="incomingCall"), []), ("teams", "call"))

    def test_reminders_and_other_apps_are_ignored(self):
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, mail(scenario="reminder"), []), ("outlook", None))
        self.assertEqual(bridge.ToastWatch.classify("Microsoft.Todos_8wekyb3d8bbwe!App", mail(), []), (None, None))
        self.assertEqual(bridge.ToastWatch.classify(OUTLOOK, b"<toast", []), ("outlook", None))


class FakeStore(bridge.ToastWatch):
    def __init__(self, buddy):
        super().__init__(buddy, start=False, db="unused")
        self.store = []
    def rows(self, after):
        return [r for r in self.store if r[0] > after]


class Watch(BridgeTest):
    def setUp(self):
        super().setUp()
        self.w = self.b.toasts = FakeStore(self.b)
        self.addCleanup(lambda: os.path.exists(bridge.CONFIG_FILE) and os.remove(bridge.CONFIG_FILE))

    def vips(self, *names):
        with open(bridge.CONFIG_FILE, "w") as f: json.dump({"vips": list(names)}, f)

    def test_what_was_there_before_is_old_news(self):
        self.w.store = [(1, OUTLOOK, mail()), (2, TEAMS, teams())]
        self.w.poll()
        self.assertEqual(self.w.last_id, 2)
        self.assertNotIn("e tap_plane", self.b.dev.sent)
        self.assertEqual(self.w.status, "watching")

    def test_new_mail_sends_one_plane(self):
        self.w.poll()
        self.w.store = [(5, OUTLOOK, mail())]
        self.w.poll()
        self.assertIn("e tap_plane", self.b.dev.sent)
        self.w.poll()                                       # seen already: nothing again
        self.assertEqual(self.b.dev.sent.count("e tap_plane"), 1)

    def test_vip_mail_holds_a_letter_until_a_tap(self):
        self.vips("Anna Chefin")
        self.w.poll()
        self.w.store = [(3, OUTLOOK, mail(sender="Anna Chefin"))]
        self.w.poll()
        self.assertEqual(self.b.mood(), "letter")
        self.b.tapped()
        self.assertEqual(self.b.mood(), "idle")

    def test_vips_as_a_comma_list(self):
        with open(bridge.CONFIG_FILE, "w") as f: json.dump({"vips": "Anna Chefin, Bert Boss"}, f)
        self.assertEqual(bridge.vip_names(), ["anna chefin", "bert boss"])

    def test_teams_call_rings_then_stops_or_is_silenced(self):
        self.w.poll()
        self.w.store = [(4, TEAMS, teams(scenario="incomingCall"))]
        self.w.poll()
        self.assertEqual(self.b.mood(), "meeting")
        self.b.tapped()
        self.assertEqual(self.b.mood(), "idle")
        self.b.ring()
        self.clock.advance(bridge.RING_SECS + 1)
        self.assertEqual(self.b.mood(), "idle")

    def test_claude_needing_you_beats_a_letter(self):
        self.vips("Anna Chefin")
        self.w.poll()
        self.b.hook({"hook_event_name": "PermissionRequest", "session_id": "a", "cwd": "/x"})
        self.w.store = [(3, OUTLOOK, mail(sender="Anna Chefin"))]
        self.w.poll()
        self.assertEqual(self.b.mood(), "alert")

    def test_no_names_or_subjects_in_the_log(self):
        self.vips("Anna Chefin")
        self.w.poll()
        self.w.store = [(6, OUTLOOK, mail(sender="Anna Chefin", subject="Top secret")), (7, OUTLOOK, mail(sender="Max Muster"))]
        with self.assertLogs("bridge", "INFO") as logs:
            self.w.poll()
        text = "\n".join(logs.output)
        for secret in ("Anna", "Chefin", "Max", "Muster", "Top secret"):
            self.assertNotIn(secret, text)


if __name__ == "__main__":
    unittest.main()
