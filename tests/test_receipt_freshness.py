"""Approved runtime regressions: sticky invalidation, read-time expiry and delivery claims."""
import copy
import hashlib
import unittest
from datetime import timedelta
from unittest.mock import patch

from test_gate import GateFixture, MemoryTransport
from crosscheck import gate
from crosscheck.gate import evaluate, instant, validate_receipt
from crosscheck.publication import publish, summary
from crosscheck.report import bind_report, report


class ReceiptFreshnessTests(GateFixture, unittest.TestCase):
    def packet(self):
        for destination in self.m["destinations"]:
            destination["authorized"] = True
        receipt = self.evaluate()
        body = summary(self.m, receipt, purpose="Verify the two-step demo",
                       checked="Two clicks and the resulting screen",
                       next_action="Inspect the result", human_action="None")
        approval = dict(reviewed=True, body_sha256=hashlib.sha256(body.encode()).hexdigest(),
                        destinations=copy.deepcopy(self.m["destinations"]))
        return receipt, body, approval, MemoryTransport(copy.deepcopy(self.target))

    def send(self, receipt, body, approval, transport):
        return publish(self.m, receipt, self.evidence, transport, body, approval,
                       report_bytes=report(self.m, receipt).encode(), clock=lambda: self.now)

    def consume(self, receipt, report_bytes=None):
        return validate_receipt(receipt, self.m, self.evidence, self.target,
                                report_bytes=report_bytes if report_bytes is not None else report(self.m, receipt).encode(),
                                clock=lambda: self.now)

    def delayed_reads(self, expiry, at_read=1):
        original = gate.evidence_bytes
        reads = 0

        def read(root, artifact):
            nonlocal reads
            data = original(root, artifact)
            reads += 1
            if reads == at_read:
                self.now = expiry + timedelta(seconds=1)
            return data

        return patch.object(gate, "evidence_bytes", side_effect=read)

    def test_known_invalidation_survives_rollback_and_repeated_retries(self):
        receipt, body, approval, transport = self.packet()
        published = self.send(receipt, body, approval, transport)
        locations = [p["comment_locator"] for p in published["publication"]]
        self.assertTrue(all(locations))
        writes = transport.writes
        transport.target["revision"] = "changed"
        blocked = self.send(published, body, approval, transport)
        self.assertEqual("BLOCKED", blocked["verdict"])
        self.assertTrue(all(p["status"] == "stale" for p in blocked["publication"]))
        for target in (transport.target, self.target, self.target):
            transport.target = copy.deepcopy(target)
            retried = self.send(blocked, body, approval, transport)
            self.assertEqual(blocked, retried)
            self.assertFalse(retried["gate_cleared"])
            self.assertEqual(locations, [p["comment_locator"] for p in retried["publication"]])
            self.assertEqual(writes, transport.writes)
            with self.assertRaises(ValueError):
                self.consume(retried)
            blocked = retried
        start = instant(self.m["session"]["finished_at"]) + timedelta(seconds=1)
        finish = start + timedelta(seconds=10)
        self.m["session"].update(verifier_id="fresh-verifier", started_at=start.isoformat(),
                                 finished_at=finish.isoformat())
        for artifact in self.m["artifacts"]:
            artifact.update(session_id="fresh-verifier", captured_at=(start + timedelta(seconds=1)).isoformat())
        self.now = finish + timedelta(seconds=1)
        fresh = self.evaluate()
        self.assertTrue(self.consume(fresh))
        recovered = self.send(fresh, body, approval, transport)
        self.assertTrue(all(p["status"] == "published" for p in recovered["publication"]))
        self.assertEqual(writes, transport.writes)

    def test_known_invalidation_without_authorized_destinations_is_sticky(self):
        receipt, body, approval, transport = self.packet()
        for destination in self.m["destinations"]:
            destination["authorized"] = False
        receipt = self.evaluate()
        transport.target["revision"] = "changed"
        blocked = self.send(receipt, body, approval, transport)
        transport.target = copy.deepcopy(self.target)
        self.assertEqual(blocked, self.send(blocked, body, approval, transport))
        self.assertEqual("BLOCKED", blocked["verdict"])
        self.assertEqual(0, transport.writes)

    def test_evaluation_and_consumption_reject_expiry_during_evidence_reads(self):
        receipt, _, _, _ = self.packet()
        expiry = instant(receipt["expires_at"])
        self.now = expiry - timedelta(seconds=1)
        self.assertTrue(self.consume(receipt))
        with self.delayed_reads(expiry):
            with self.assertRaises(ValueError):
                self.consume(receipt)
        self.now = expiry - timedelta(seconds=1)
        with self.delayed_reads(expiry):
            result = evaluate(self.m, self.evidence, self.target, clock=lambda: self.now)
        self.assertEqual("BLOCKED", result["verdict"])
        self.assertFalse(result["gate_cleared"])
        self.assertEqual(["stale-session"], [p["code"] for p in result["problems"]])
        self.assertEqual(result["criterion_totals"]["required"]["total"],
                         result["criterion_totals"]["required"]["blocked"])
        self.assertEqual(expiry + timedelta(seconds=1), instant(result["evaluated_at"]))
        with self.assertRaises(ValueError):
            self.consume(receipt)

    def test_consumption_rechecks_expiry_after_evaluation_completes(self):
        receipt, _, _, _ = self.packet()
        expiry = instant(receipt["expires_at"])
        samples = iter((expiry - timedelta(seconds=1), expiry - timedelta(seconds=1),
                        expiry + timedelta(seconds=1)))
        with self.assertRaisesRegex(ValueError, "receipt expired during consumption"):
            validate_receipt(receipt, self.m, self.evidence, self.target,
                             report_bytes=report(self.m, receipt).encode(), clock=lambda: next(samples))

    def test_precomputed_invalid_receipts_are_labelled_stale_without_reads_or_writes(self):
        for cause in ("stale-target", "stale-session", "stale-evidence", "artifact-integrity"):
            with self.subTest(cause=cause):
                _, body, approval, transport = self.packet()
                self.m["destinations"][-1]["authorized"] = False
                original_manifest = copy.deepcopy(self.m)
                original_now = self.now
                target = copy.deepcopy(self.target)
                artifact = self.m["artifacts"][0]
                path = self.evidence / artifact["path"]
                original_bytes = path.read_bytes()
                try:
                    if cause == "stale-target":
                        target["revision"] = "changed"
                    elif cause == "stale-session":
                        self.now = instant(self.m["session"]["finished_at"]) + timedelta(seconds=self.m["freshness_seconds"] + 1)
                    elif cause == "stale-evidence":
                        artifact["captured_at"] = (instant(self.m["session"]["started_at"]) - timedelta(seconds=1)).isoformat()
                    else:
                        path.write_bytes(b"changed evidence")
                    blocked = evaluate(self.m, self.evidence, target, now=self.now)
                    self.assertIn(cause, [p["code"] for p in blocked["problems"]])
                    self.now = original_now
                    path.write_bytes(original_bytes)
                    with patch.object(transport, "current_target", side_effect=AssertionError("unexpected target read")), \
                            patch.object(gate, "evidence_bytes", side_effect=AssertionError("unexpected evidence read")):
                        result = self.send(blocked, body, approval, transport)
                        self.assertEqual("BLOCKED", result["verdict"])
                        self.assertFalse(result["gate_cleared"])
                        self.assertEqual(["stale", "stale", "not-authorized"],
                                         [p["status"] for p in result["publication"]])
                        self.assertTrue(all(p["reason"] for p in result["publication"] if p["status"] == "stale"))
                        self.assertEqual(result, self.send(result, body, approval, transport))
                    self.assertEqual(0, transport.writes)
                finally:
                    path.write_bytes(original_bytes)
                    self.m = original_manifest
                    self.now = original_now

    def test_expiry_during_publication_reads_prevents_send_and_reuse(self):
        for existing in (False, True):
            for phase in ("initial", "before-write"):
                with self.subTest(existing=existing, phase=phase):
                    receipt, body, approval, transport = self.packet()
                    if existing:
                        receipt = self.send(receipt, body, approval, transport)
                    writes = transport.writes
                    comments = copy.deepcopy(transport.comments)
                    expiry = instant(receipt["expires_at"])
                    self.now = expiry - timedelta(seconds=1)
                    at_read = 1 if phase == "initial" else 3 * len(self.m["artifacts"]) + 1
                    with self.delayed_reads(expiry, at_read):
                        result = self.send(receipt, body, approval, transport)
                    self.assertEqual("BLOCKED", result["verdict"])
                    self.assertFalse(result["gate_cleared"])
                    self.assertTrue(all(p["status"] == "stale" for p in result["publication"]))
                    self.assertEqual(writes, transport.writes)
                    self.assertEqual(comments, transport.comments)
                    if existing:
                        self.assertEqual([p["comment_locator"] for p in receipt["publication"]],
                                         [p["comment_locator"] for p in result["publication"]])
                    self.now = instant(self.m["session"]["finished_at"]) + timedelta(seconds=1)

    def test_publication_expiry_controls(self):
        for expired in (False, True):
            with self.subTest(expired=expired):
                receipt, body, approval, transport = self.packet()
                expiry = instant(receipt["expires_at"])
                self.now = expiry + timedelta(seconds=1 if expired else -1)
                result = self.send(receipt, body, approval, transport)
                self.assertEqual("BLOCKED" if expired else "PASS", result["verdict"])
                self.assertEqual(0 if expired else len(self.m["destinations"]), transport.writes)
                self.now = instant(self.m["session"]["finished_at"]) + timedelta(seconds=1)

    def test_matching_reports_cannot_legitimize_contradictory_publication(self):
        receipt, body, approval, transport = self.packet()
        for mutation in ("missing-location", "blank-location", "unauthorized", "stale-pass"):
            with self.subTest(mutation=mutation):
                manifest = copy.deepcopy(self.m)
                candidate = copy.deepcopy(receipt)
                state = candidate["publication"][0]
                state.update(status="published", comment_locator="https://example.test/comments/pr")
                if mutation == "missing-location":
                    state["comment_locator"] = None
                elif mutation == "blank-location":
                    state["comment_locator"] = " \t\n"
                elif mutation == "unauthorized":
                    self.m["destinations"][0]["authorized"] = False
                    candidate = self.evaluate()
                    candidate["publication"][0].update(state)
                else:
                    state["status"] = "stale"
                candidate = bind_report(self.m, candidate)
                self.assertEqual(hashlib.sha256(report(self.m, candidate).encode()).hexdigest(),
                                 candidate["report_sha256"])
                with self.assertRaises(ValueError):
                    self.consume(candidate)
                with self.assertRaises(ValueError):
                    self.send(candidate, body, approval, transport)
                self.assertEqual(0, transport.writes)
                self.m = manifest

    def test_legitimate_delivery_states_and_legacy_report_remain_consumable(self):
        self.packet()
        for status in ("pending", "failed", "published", "not-authorized"):
            with self.subTest(status=status):
                self.m["destinations"][0]["authorized"] = status != "not-authorized"
                candidate = self.evaluate()
                candidate["publication"][0].update(status=status,
                    comment_locator="https://example.test/comments/pr" if status in ("failed", "published") else None)
                candidate = bind_report(self.m, candidate)
                self.assertTrue(self.consume(candidate))
                self.assertEqual("PASS", candidate["verdict"])
                legacy = report(self.m, candidate).replace("# Crosscheck QA report\n", "# Final Boss QA report\n", 1).encode()
                candidate["report_sha256"] = hashlib.sha256(legacy).hexdigest()
                self.assertTrue(self.consume(candidate, legacy))


if __name__ == "__main__":
    unittest.main()
