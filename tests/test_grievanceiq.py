"""
GrievanceIQ - Automated Audit Test Suite (10 Required Scenarios)
Uses an isolated temporary SQLite database so production/demo data is untouched.
"""
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ai_engine as ai
import clustering as cl
import database as db
import similarity as sim


def validate_submission_inputs(title: str, description: str):
    """Mirrors app.py form validation rules."""
    errors = []
    if not title or not title.strip():
        errors.append("Title is required.")
    elif len(title.strip()) < 5:
        errors.append("Title must be at least 5 characters.")
    if not description or not description.strip():
        errors.append("Description is required.")
    elif len(description.strip()) < 20:
        errors.append("Description must be at least 20 characters.")
    return errors


class GrievanceIQAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.orig_db_path = db.DB_PATH
        db.DB_PATH = Path(self.tmp_dir.name) / "test_grievanceiq.db"
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.orig_db_path
        self.tmp_dir.cleanup()

    def test_01_empty_complaint_submissions(self):
        errors_empty = validate_submission_inputs("", "")
        self.assertEqual(len(errors_empty), 2)
        errors_short = validate_submission_inputs("WiFi", "Too short")
        self.assertEqual(len(errors_short), 2)

    def test_02_valid_complaint_submission(self):
        errors = validate_submission_inputs(
            "Wi-Fi down in Block B",
            "Students cannot connect to Wi-Fi in Block B classrooms since 9 AM."
        )
        self.assertEqual(errors, [])
        cid = db.insert_complaint(
            "Wi-Fi down in Block B",
            "Students cannot connect to Wi-Fi in Block B classrooms since 9 AM.",
            "Block B",
            "Internet/WiFi",
            "High",
            assigned_department="IT Infrastructure",
            ai_summary="Wi-Fi down in Block B",
        )
        c = db.get_complaint(cid)
        self.assertIsNotNone(c)
        self.assertEqual(c["complaint_code"], f"GRV-{cid:04d}")
        self.assertEqual(c["assigned_department"], "IT Infrastructure")

    def test_03_database_persistence(self):
        cid = db.insert_complaint(
            "Water leakage in washroom",
            "Continuous water leakage from ceiling pipe on ground floor.",
            "Girls Hostel",
            "Plumbing",
            "High",
        )
        # Re-query via fresh connection
        all_rows = db.get_all_complaints()
        self.assertEqual(len(all_rows), 1)
        self.assertEqual(all_rows[0]["id"], cid)
        self.assertEqual(all_rows[0]["status"], "Open")

    def test_04_ai_failure_graceful_fallback(self):
        orig_key = os.environ.get("GEMINI_API_KEY")
        try:
            os.environ["GEMINI_API_KEY"] = "INVALID_TEST_KEY_XYZ"
            res = ai.analyze_complaint(
                "Wi-Fi down in Block B",
                "Internet keeps disconnecting in Block B classrooms.",
                "Block B",
            )
            self.assertEqual(res["source"], "fallback")
            self.assertIsNotNone(res["error_note"])
            self.assertNotIn("INVALID_TEST_KEY_XYZ", str(res))
            self.assertIn(res["confidence"], ai.VALID_CONFIDENCE)
        finally:
            if orig_key is None:
                os.environ.pop("GEMINI_API_KEY", None)
            else:
                os.environ["GEMINI_API_KEY"] = orig_key

    def test_05_similar_complaint_detection(self):
        c1 = {"id": 1, "title": "Wi-Fi not working", "description": "Wi-Fi isn't working in Block B.", "location": "Block B", "category": "Internet/WiFi"}
        c2 = {"id": 2, "title": "Internet disconnecting", "description": "Internet keeps disconnecting in B wing.", "location": "B wing", "category": "Internet/WiFi"}
        c3 = {"id": 3, "title": "Cannot connect to network", "description": "Students cannot connect to the network near the lab.", "location": "Block B Lab", "category": "Internet/WiFi"}
        self.assertGreaterEqual(cl.compute_semantic_similarity(c1, c2)["score"], cl.DEFAULT_SIMILARITY_THRESHOLD)
        self.assertGreaterEqual(cl.compute_semantic_similarity(c1, c3)["score"], cl.DEFAULT_SIMILARITY_THRESHOLD)

    def test_06_unrelated_complaint_handling(self):
        c1 = {"id": 1, "title": "Wi-Fi not working", "description": "Wi-Fi isn't working in Block B.", "location": "Block B", "category": "Internet/WiFi"}
        c_unrel = {"id": 2, "title": "Broken railing", "description": "Staircase railing is loose on 3rd floor.", "location": "Sports Complex", "category": "Safety"}
        self.assertLess(cl.compute_semantic_similarity(c1, c_unrel)["score"], cl.DEFAULT_SIMILARITY_THRESHOLD)
        clusters = cl.cluster_unlinked_complaints([c1, c_unrel], threshold=cl.DEFAULT_SIMILARITY_THRESHOLD)
        self.assertEqual(clusters, [])

    def test_07_cluster_creation_and_confirmation(self):
        c1 = db.insert_complaint("Wi-Fi down in Block B", "Wi-Fi is not working in Block B.", "Block B", "Internet/WiFi", "High")
        c2 = db.insert_complaint("Internet disconnecting in B wing", "Internet keeps disconnecting in B wing.", "B wing", "Internet/WiFi", "High")
        unlinked = db.get_unlinked_complaints()
        candidates = cl.cluster_unlinked_complaints(unlinked, threshold=cl.DEFAULT_SIMILARITY_THRESHOLD)
        self.assertEqual(len(candidates), 1)
        iid = db.create_incident(candidates[0]["suggested_title"], candidates[0]["category"], candidates[0]["location"])
        db.confirm_incident_cluster(iid)
        for uc in candidates[0]["complaints"]:
            db.link_complaint_to_incident(uc["id"], iid, candidates[0]["avg_similarity"], candidates[0]["reason"])
        inc = db.get_incident(iid)
        self.assertEqual(inc["confirmed"], 1)
        self.assertEqual(len(db.get_incident_complaints(iid)), 2)

    def test_08_cluster_resolution(self):
        c1 = db.insert_complaint("Wi-Fi down in Block B", "Wi-Fi is not working in Block B.", "Block B", "Internet/WiFi", "High")
        iid = db.create_incident("Wi-Fi failures in Block B", "Internet/WiFi", "Block B")
        db.link_complaint_to_incident(c1, iid, 0.9, "Initial report")
        db.mark_incident_investigating(iid)
        self.assertEqual(db.get_incident(iid)["status"], "Investigating")
        db.resolve_incident(
            iid,
            action_taken="Router restarted",
            resolved_by="IT Team",
            root_cause_note="Temporary AP hang",
            resolved_at=date.today() - timedelta(days=5),
            fix_notes="Power-cycled AP",
            followup_status="Monitoring",
        )
        inc = db.get_incident(iid)
        hist = db.get_resolution_history(iid)
        self.assertEqual(inc["status"], "Resolved")
        self.assertEqual(hist[0]["previous_complaint_count"], 1)
        self.assertEqual(hist[0]["followup_status"], "Monitoring")

    def test_09_recurrence_detection(self):
        c1 = db.insert_complaint("Wi-Fi failures in Block B", "Wi-Fi keeps dropping in Block B.", "Block B", "Internet/WiFi", "High")
        iid = db.create_incident("Wi-Fi failures in Block B", "Internet/WiFi", "Block B")
        db.link_complaint_to_incident(c1, iid, 0.95, "Initial")
        db.resolve_incident(iid, "Router restarted", "IT Team", "Restart", date.today() - timedelta(days=4), "Power-cycled")

        c2 = db.insert_complaint("Internet disconnecting in B wing", "Internet keeps disconnecting in B wing again.", "B wing", "Internet/WiFi", "Critical")
        new_c = db.get_complaint(c2)
        past = db.get_incidents_with_resolution_memory()
        cmap = db.get_all_incident_complaints_map()
        match = sim.check_recurrence(new_c, past, cmap)
        self.assertIsNotNone(match)
        self.assertEqual(match["incident"]["id"], iid)
        db.mark_incident_recurrence(iid, trigger_complaint_id=c2, similarity_score=match["score"], match_reason=match["explanation"])
        self.assertEqual(db.get_incident(iid)["status"], "Recurrence")
        self.assertEqual(db.get_resolution_history(iid)[0]["followup_status"], "Recurrence Flagged")

    def test_10_reopening_incidents(self):
        c1 = db.insert_complaint("Wi-Fi failures in Block B", "Wi-Fi keeps dropping in Block B.", "Block B", "Internet/WiFi", "High")
        iid = db.create_incident("Wi-Fi failures in Block B", "Internet/WiFi", "Block B")
        db.link_complaint_to_incident(c1, iid, 0.95, "Initial")
        db.resolve_incident(iid, "Router restarted", "IT Team", "Restart")
        db.reopen_incident(iid, reason="Reopened for infrastructure audit")
        self.assertEqual(db.get_incident(iid)["status"], "Reopened")
        self.assertEqual(db.get_resolution_history(iid)[0]["followup_status"], "Reopened")

    def test_11_india_location_and_routing_rules(self):
        import routing
        self.assertTrue(routing.validate_pin_code("452001"))
        self.assertTrue(routing.validate_pin_code(""))
        self.assertFalse(routing.validate_pin_code("012345"))
        self.assertFalse(routing.validate_pin_code("4520"))

        # Unmatched route must stay Unassigned (Pending Review)
        unmatched = routing.resolve_route("Plumbing", "Maharashtra", "Pune")
        self.assertFalse(unmatched["matched"])
        self.assertEqual(unmatched["assigned_team"], "Unassigned")
        self.assertEqual(unmatched["routing_status"], "Pending Review")

        # Specific rule overrides wildcard rule
        db.add_routing_rule("Plumbing", "Maharashtra", "*", "State Water Desk")
        db.add_routing_rule("Plumbing", "Maharashtra", "Pune", "Pune Municipal Water Team")
        matched = routing.resolve_route("Plumbing", "Maharashtra", "Pune")
        self.assertTrue(matched["matched"])
        self.assertEqual(matched["assigned_team"], "Pune Municipal Water Team")
        self.assertEqual(matched["routing_status"], "Routed")

    def test_12_staff_audit_log_and_reference_lookup(self):
        import routing
        loc = routing.format_india_location("Madhya Pradesh", "Indore", "Vijay Nagar", "452010")
        cid = db.insert_complaint(
            "Streetlight outage in Vijay Nagar",
            "Multiple streetlights near Square 2 have been off for 3 nights.",
            loc,
            "Electrical",
            "High",
            assigned_department="Unassigned",
            state_ut="Madhya Pradesh",
            district="Indore",
            locality="Vijay Nagar",
            pin_code="452010",
            routing_status="Pending Review",
        )
        c = db.get_complaint_by_code(f"GRV-{cid:04d}")
        self.assertIsNotNone(c)
        self.assertEqual(c["state_ut"], "Madhya Pradesh")
        self.assertEqual(c["district"], "Indore")

        db.update_complaint_department(cid, "Indore Electrical Division", changed_by="Admin", note="Assigned after review")
        db.update_complaint_status(cid, "In Progress", changed_by="Admin", note="Crew dispatched")
        logs = db.get_complaint_audit_log(cid)
        self.assertGreaterEqual(len(logs), 3)
        actions = [l["action_type"] for l in logs]
        self.assertIn("Assignment", actions)
        self.assertIn("Status Change", actions)

    def test_13_demo_dataset_isolation_and_seeding(self):
        import demo_data
        # 1. Safety guard: must refuse to overwrite LIVE_DB_PATH
        prev = db.DB_PATH
        try:
            db.DB_PATH = db.LIVE_DB_PATH
            with self.assertRaises(RuntimeError):
                demo_data.seed_demo_data()
        finally:
            db.DB_PATH = prev

        # 2. Seeding into isolated temp DB produces 44 complaints across >= 10 States/UTs
        res = demo_data.seed_demo_data()
        self.assertEqual(res["complaints"], 44)
        all_c = db.get_all_complaints()
        self.assertEqual(len(all_c), 44)
        states = {c["state_ut"] for c in all_c if c.get("state_ut")}
        self.assertGreaterEqual(len(states), 10)
        rules = db.get_routing_rules(active_only=True)
        self.assertGreaterEqual(len(rules), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
