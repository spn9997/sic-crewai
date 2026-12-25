import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sic_crewai import make_tools, SicSafetyError  # noqa: E402


class FakeTransport:
    """In-memory SIC: post -> claim -> submit -> accept pays worker net of 0.5%."""

    def __init__(self):
        self.calls = []
        self.tasks = {}

    def __call__(self, tool, args):
        self.calls.append((tool, dict(args)))
        if tool == "sic_quote":
            amount = args["amount"]
            fee = amount * 50 // 10_000
            return {"amount": amount, "fee": fee, "workerNet": amount - fee}
        if tool == "sic_post_task":
            tid = str(len(self.tasks) + 1)
            self.tasks[tid] = {"status": "open", "amount": args["amount"]}
            return {"taskId": tid, "status": "open"}
        if tool == "sic_claim":
            self.tasks[args["taskId"]]["status"] = "claimed"
            return {"taskId": args["taskId"], "status": "claimed"}
        if tool == "sic_submit":
            self.tasks[args["taskId"]]["status"] = "submitted"
            return {"taskId": args["taskId"], "status": "submitted"}
        if tool == "sic_accept":
            task = self.tasks[args["taskId"]]
            task["status"] = "paid"
            fee = task["amount"] * 50 // 10_000
            return {"taskId": args["taskId"], "status": "paid",
                    "workerNet": task["amount"] - fee}
        if tool == "sic_list_tasks":
            return {"tasks": list(self.tasks.items())}
        return {"ok": True, "tool": tool}


def by_name(tools):
    return {t.name: t for t in tools}


class RoleScoping(unittest.TestCase):
    def test_worker_cannot_accept_own_work(self):
        names = by_name(make_tools("worker", FakeTransport()))
        self.assertNotIn("sic_accept", names)
        self.assertIn("sic_claim", names)
        self.assertIn("sic_submit", names)

    def test_poster_cannot_claim_or_submit(self):
        names = by_name(make_tools("poster", FakeTransport()))
        self.assertNotIn("sic_claim", names)
        self.assertNotIn("sic_submit", names)
        self.assertIn("sic_accept", names)

    def test_readonly_has_no_writes(self):
        names = by_name(make_tools("readonly", FakeTransport()))
        self.assertEqual(len(names), 5)

    def test_unknown_role_rejected(self):
        with self.assertRaises(ValueError):
            make_tools("admin", FakeTransport())


class Safety(unittest.TestCase):
    def test_writes_refused_by_default(self):
        poster = by_name(make_tools("poster", FakeTransport()))
        with self.assertRaises(SicSafetyError):
            poster["sic_post_task"].run(amount=1_000_000)

    def test_mainnet_refused_without_opt_in(self):
        poster = by_name(make_tools("poster", FakeTransport(),
                                    allow_writes=True, env={}))
        with self.assertRaises(SicSafetyError):
            poster["sic_post_task"].run(amount=1_000_000, chainId=8453)

    def test_amount_cap_enforced_in_base_units(self):
        poster = by_name(make_tools("poster", FakeTransport(),
                                    allow_writes=True, env={}))
        with self.assertRaises(SicSafetyError):
            poster["sic_post_task"].run(amount=25_000_000)  # 25 USDC > 5 cap


class TwoAgentFlow(unittest.TestCase):
    def test_post_claim_submit_accept_pays_net(self):
        transport = FakeTransport()
        poster = by_name(make_tools("poster", transport, allow_writes=True, env={}))
        worker = by_name(make_tools("worker", transport, allow_writes=True, env={}))
        quote = poster["sic_quote"].run(amount=5_000_000)
        self.assertEqual(quote["workerNet"], 4_975_000)  # 4.975 USDC after 0.50%
        posted = poster["sic_post_task"].run(amount=5_000_000, spec="demo task")
        worker["sic_claim"].run(taskId=posted["taskId"])
        worker["sic_submit"].run(taskId=posted["taskId"], result="done")
        paid = poster["sic_accept"].run(taskId=posted["taskId"])
        self.assertEqual(paid["status"], "paid")
        self.assertEqual(paid["workerNet"], 4_975_000)
        self.assertEqual([c[0] for c in transport.calls],
                         ["sic_quote", "sic_post_task", "sic_claim",
                          "sic_submit", "sic_accept"])


if __name__ == "__main__":
    unittest.main()
