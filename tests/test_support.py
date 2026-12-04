"""Shared support mailboxes through the classic Outlook (class SupportWatch). Runs anywhere: Outlook is
replaced by a fake that returns ids of unread mails per mailbox."""
import json, os, unittest

from test_bridge import bridge, BridgeTest

BOX = "Vivendi Support"


class FakeOutlook(bridge.SupportWatch):
    def __init__(self, buddy):
        super().__init__(buddy, start=False)
        self.unread = {BOX: [], "CareCenter Support-Mailbox": [], "Someone Else": ["x"]}
    def fetch(self, names):
        return {b: list(ids) for b, ids in self.unread.items() if any(n.lower() in b.lower() for n in names)}


class Support(BridgeTest):
    def setUp(self):
        super().setUp()
        self.w = self.b.support = FakeOutlook(self.b)
        self.names = ["vivendi", "CareCenter"]

    def poll(self):
        self.w.poll(self.names)

    def test_what_is_unread_at_start_is_old_news(self):
        self.w.unread[BOX] = ["old1", "old2"]
        self.poll()
        self.assertEqual(self.b.mood(), "idle")
        self.assertEqual(self.w.counts[BOX], {"unread": 2, "new": 0})
        self.assertNotIn("Someone Else", self.w.counts)

    def test_a_new_mail_holds_a_letter_until_it_is_read(self):
        self.w.unread[BOX] = ["old"]
        self.poll()
        self.w.unread[BOX] = ["old", "new1"]
        self.poll()
        self.assertEqual(self.b.mood(), "letter")
        self.assertEqual(self.w.counts[BOX], {"unread": 2, "new": 1})
        self.w.unread[BOX] = ["old"]                        # someone read it
        self.poll()
        self.assertEqual(self.b.mood(), "idle")
        self.assertEqual(self.w.counts[BOX]["new"], 0)

    def test_a_tap_means_seen_and_only_later_mail_brings_it_back(self):
        self.poll()
        self.w.unread[BOX] = ["new1"]
        self.poll()
        self.b.tapped()
        self.assertEqual(self.b.mood(), "idle")
        self.poll()                                         # still unread, but seen: no letter
        self.assertEqual(self.b.mood(), "idle")
        self.assertEqual(self.w.counts[BOX], {"unread": 1, "new": 0})
        self.w.unread[BOX] = ["new1", "new2"]
        self.poll()
        self.assertEqual(self.b.mood(), "letter")

    def test_letter_stays_while_more_arrive_and_goes_when_all_are_read(self):
        self.poll()
        self.w.unread[BOX] = ["a"]
        self.poll()
        self.w.unread[BOX] = ["a", "b"]
        self.poll()
        self.assertEqual(self.w.counts[BOX]["new"], 2)
        self.w.unread[BOX] = ["b"]
        self.poll()
        self.assertEqual(self.b.mood(), "letter")
        self.w.unread[BOX] = []
        self.poll()
        self.assertEqual(self.b.mood(), "idle")

    def test_both_mailboxes_and_a_missing_one_reported(self):
        self.names = ["vivendi", "carecenter", "Nowhere"]
        self.poll()
        self.assertEqual(set(self.w.counts), {BOX, "CareCenter Support-Mailbox"})
        self.assertIn("Nowhere", self.w.status)
        self.assertEqual(self.b.status()["support"]["boxes"][BOX], {"unread": 0, "new": 0})

    def test_mailboxes_from_config(self):
        self.addCleanup(lambda: os.path.exists(bridge.CONFIG_FILE) and os.remove(bridge.CONFIG_FILE))
        with open(bridge.CONFIG_FILE, "w") as f: json.dump({"support_mailboxes": "Vivendi Support, CareCenter"}, f)
        self.assertEqual(bridge.support_mailboxes(), ["Vivendi Support", "CareCenter"])


if __name__ == "__main__":
    unittest.main()
