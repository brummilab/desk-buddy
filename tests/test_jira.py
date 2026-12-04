"""A Jira Service Management queue (class JiraWatch). Runs anywhere: Jira's REST API is replaced by a fake that
answers the three read-only calls the watch makes."""
import json, os, unittest

from test_bridge import bridge, BridgeTest

SETTINGS = ("https://example.atlassian.net", "me@example.org", "secret-token", "ITSD", "72")


class FakeJira:
    def __init__(self):
        self.tickets = {}                     # key -> priority name, or None when the queue hides priority
        self.calls = []
    def __call__(self, path, params=None):
        self.calls.append(path)
        if path == "/rest/servicedeskapi/servicedesk":
            return {"values": [{"id": "9", "projectKey": "OTHER"}, {"id": "4", "projectKey": "ITSD"}]}
        if path == "/rest/servicedeskapi/servicedesk/4/queue/72/issue":
            vals = [{"key": k, "fields": ({"priority": {"name": p}} if p else {})} for k, p in self.tickets.items()]
            start = (params or {}).get("start", 0)
            return {"values": vals[start:start + 50], "isLastPage": start + 50 >= len(vals)}
        if path in ("/rest/api/3/search/jql", "/rest/api/2/search"):
            return {"issues": [{"key": k, "fields": {"priority": {"name": "High"}}} for k in self.tickets]}
        raise AssertionError("unexpected call " + path)


class Jira(BridgeTest):
    def setUp(self):
        super().setUp()
        self.api = FakeJira()
        self.w = self.b.jira = bridge.JiraWatch(self.b, start=False, api=self.api)

    def poll(self):
        self.w.poll(SETTINGS)

    def test_what_is_in_the_queue_at_start_is_old_news(self):
        self.api.tickets = {"ITSD-1": "High", "ITSD-2": "Medium"}
        self.poll()
        self.assertEqual(self.b.mood(), "idle")
        self.assertNotIn("e tap_plane", self.b.dev.sent)
        self.assertEqual(self.w.counts, {"in_queue": 2, "urgent": 1})
        self.assertEqual(self.b.status()["jira"]["queue"], "ITSD queue 72")

    def test_a_new_ticket_sends_a_plane_with_its_sound(self):
        self.poll()
        self.api.tickets = {"ITSD-3": "Medium"}
        self.poll()
        self.assertIn("e tap_plane", self.b.dev.sent)
        self.assertIn("plane", self.b.sounds.played)
        self.assertEqual(self.b.mood(), "idle")

    def test_an_urgent_ticket_holds_a_letter_until_a_tap_or_until_it_leaves_the_queue(self):
        self.poll()
        self.api.tickets = {"ITSD-4": "Highest"}
        self.poll()
        self.assertEqual(self.b.mood(), "letter")
        self.assertIn("slack_vip", self.b.sounds.played)
        self.b.tapped()
        self.assertEqual(self.b.mood(), "idle")
        self.poll()                                          # still in the queue, but seen: stays away
        self.assertEqual(self.b.mood(), "idle")
        self.api.tickets = {"ITSD-5": "Hoch"}
        self.poll()
        self.assertEqual(self.b.mood(), "letter")
        self.api.tickets = {}                                # done
        self.poll()
        self.assertEqual(self.b.mood(), "idle")

    def test_priority_is_looked_up_when_the_queue_hides_it(self):
        self.poll()
        self.api.tickets = {"ITSD-6": None}
        self.poll()
        self.assertIn("/rest/api/3/search/jql", self.api.calls)          # Jira Cloud's search
        self.assertEqual(self.b.mood(), "letter")            # the lookup says High

    def test_jira_data_center_uses_its_own_search(self):
        dc = ("https://service.example.org", "", "pat", "ITSD", "72")
        self.w.poll(dc)
        self.api.tickets = {"ITSD-7": None}
        self.w.poll(dc)
        self.assertIn("/rest/api/2/search", self.api.calls)

    def test_settings_need_everything_and_a_queue_number(self):
        self.addCleanup(lambda: os.path.exists(bridge.CONFIG_FILE) and os.remove(bridge.CONFIG_FILE))
        cfg = {"jira_site": "example.atlassian.net", "jira_email": "me@example.org", "jira_token": "t", "jira_queue": "ITSD/72"}
        with open(bridge.CONFIG_FILE, "w") as f: json.dump(cfg, f)
        self.assertEqual(bridge.JiraWatch.settings(), ("https://example.atlassian.net", "me@example.org", "t", "ITSD", "72"))
        with open(bridge.CONFIG_FILE, "w") as f: json.dump({**cfg, "jira_queue": "ITSD"}, f)
        self.assertIsNone(bridge.JiraWatch.settings())
        dc = {"jira_site": "service.example.org", "jira_token": "pat", "jira_queue": "ITSD/72"}   # Data Center: no email
        with open(bridge.CONFIG_FILE, "w") as f: json.dump(dc, f)
        self.assertEqual(bridge.JiraWatch.settings(), ("https://service.example.org", "", "pat", "ITSD", "72"))

    def test_only_get_requests_and_no_token_in_the_log(self):
        import urllib.request
        sent = []
        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def read(self): return b'{"values": []}'
        def fake_urlopen(req, timeout=None):
            sent.append(req); return Resp()
        self.w = bridge.JiraWatch(self.b, start=False)
        self.w._cfg = SETTINGS
        orig = urllib.request.urlopen
        urllib.request.urlopen = fake_urlopen
        try:
            with self.assertLogs("bridge", "INFO") as logs:
                bridge.log.info("marker")
                self.w._get("/rest/servicedeskapi/servicedesk", {"limit": 100})
        finally:
            urllib.request.urlopen = orig
        self.assertEqual([r.get_method() for r in sent], ["GET"])
        self.assertTrue(sent[0].get_header("Authorization").startswith("Basic "))       # Cloud: email + token
        self.assertNotIn("secret-token", "\n".join(logs.output))
        self.w._cfg = ("https://service.example.org", "", "pat-123", "ITSD", "72")     # Data Center: bearer
        urllib.request.urlopen = fake_urlopen
        try:
            self.w._get("/rest/servicedeskapi/servicedesk")
        finally:
            urllib.request.urlopen = orig
        self.assertEqual(sent[1].get_header("Authorization"), "Bearer pat-123")


if __name__ == "__main__":
    unittest.main()
