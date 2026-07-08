"""
Integration Test Suite for CRM Agent & Tools
Run from backend/: python test_agent.py
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.tools import (
    search_hcp_tool,
    list_brochures_tool,
    log_interaction_tool,
    edit_interaction_tool,
    schedule_followup_tool,
    finalize_interaction_tool,
)


def assert_success(data, test_name):
    assert data["status"] == "success", f"FAIL: {test_name} — got status '{data['status']}'"
    print(f"   ✅ {test_name}")


def run_tests():
    print("=" * 60)
    print("  CRM AGENT & TOOLS — INTEGRATION TEST SUITE")
    print("=" * 60)
    passed = 0
    total = 0

    # ── Test 1: List Brochures ──
    total += 1
    print("\n📋 Test 1: list_brochures_tool")
    res = json.loads(list_brochures_tool.invoke({}))
    assert_success(res, "List brochures returns success")
    assert len(res["data"]) == 5, f"Expected 5 brochures, got {len(res['data'])}"
    print(f"   Found: {len(res['data'])} brochures")
    passed += 1

    # ── Test 2: Search HCPs ──
    total += 1
    print("\n🔍 Test 2: search_hcp_tool (query='Cardiology')")
    res = json.loads(search_hcp_tool.invoke({"query": "Cardiology"}))
    assert_success(res, "Search returns success")
    assert len(res["data"]) >= 1, "Expected at least 1 cardiologist"
    assert res["selected_hcp"]["name"] == "Dr. Michael Patel"
    print(f"   Found: {res['selected_hcp']['name']}")
    passed += 1

    # ── Test 3: Search with no results ──
    total += 1
    print("\n🔍 Test 3: search_hcp_tool (query='Dermatology')")
    res = json.loads(search_hcp_tool.invoke({"query": "Dermatology"}))
    assert_success(res, "Search returns success (0 matches)")
    assert len(res["data"]) == 0, "Expected 0 dermatologists"
    print(f"   Correctly returned 0 results")
    passed += 1

    # ── Test 4: Log Interaction ──
    total += 1
    print("\n✍️  Test 4: log_interaction_tool")
    res = json.loads(log_interaction_tool.invoke({
        "hcp_name": "Dr. Michael Patel",
        "date": "today",
        "sentiment": "Positive",
        "summary": "Met Dr. Patel. Presented CardioVast 10mg clinical study results.",
        "brochures_shared": ["CardioVast 10mg Brochure"],
        "followup_date": "next monday",
        "followup_notes": "Send efficacy handbook",
    }))
    assert_success(res, "Log interaction returns success")
    fu = res["form_updates"]
    assert fu["hcp_name"] == "Dr. Michael Patel", f"HCP name mismatch: {fu['hcp_name']}"
    assert fu["sentiment"] == "Positive", f"Sentiment mismatch: {fu['sentiment']}"
    assert "CardioVast 10mg Brochure" in fu["brochures_shared"]
    assert fu["followup_date"], "Follow-up date should be set"
    print(f"   Form populated: {fu['hcp_name']}, {fu['sentiment']}, {len(fu['brochures_shared'])} brochure(s)")
    passed += 1

    # ── Test 5: Edit Interaction (partial update) ──
    total += 1
    print("\n✏️  Test 5: edit_interaction_tool (change sentiment + followup)")
    res = json.loads(edit_interaction_tool.invoke({
        "updates": {
            "sentiment": "Neutral",
            "followup_notes": "Deliver coupon cards instead",
        }
    }))
    assert_success(res, "Edit returns success")
    eu = res["form_updates"]
    assert eu["sentiment"] == "Neutral", f"Sentiment not updated: {eu['sentiment']}"
    assert eu["followup_notes"] == "Deliver coupon cards instead"
    # Verify it only changed requested fields
    assert "summary" not in eu, "Edit should NOT touch summary field"
    assert "date" not in eu, "Edit should NOT touch date field"
    print(f"   Correctly updated: {list(eu.keys())} (other fields untouched)")
    passed += 1

    # ── Test 6: Edit with invalid field (should be ignored) ──
    total += 1
    print("\n✏️  Test 6: edit_interaction_tool (invalid field 'id')")
    res = json.loads(edit_interaction_tool.invoke({
        "updates": {"id": 999, "sentiment": "Positive"}
    }))
    assert_success(res, "Edit ignores disallowed fields")
    assert "id" not in res["form_updates"], "Should NOT allow editing 'id'"
    assert res["form_updates"]["sentiment"] == "Positive"
    print(f"   'id' correctly blocked. Only updated: {list(res['form_updates'].keys())}")
    passed += 1

    # ── Test 7: Schedule Follow-up ──
    total += 1
    print("\n📅 Test 7: schedule_followup_tool")
    res = json.loads(schedule_followup_tool.invoke({
        "followup_date": "next tuesday",
        "followup_notes": "Call office to schedule lunch presentation",
    }))
    assert_success(res, "Schedule follow-up returns success")
    assert res["form_updates"]["followup_date"], "Follow-up date should be resolved"
    print(f"   Scheduled: {res['form_updates']['followup_date']}")
    passed += 1

    # ── Test 8: Finalize Interaction ──
    total += 1
    print("\n💾 Test 8: finalize_interaction_tool")
    res = json.loads(finalize_interaction_tool.invoke({}))
    assert_success(res, "Finalize returns success")
    assert res["form_updates"]["status"] == "Completed"
    assert res.get("finalize_request") is True
    print(f"   Status set to: {res['form_updates']['status']}")
    passed += 1

    # ── Test 9: Input Sanitization ──
    total += 1
    print("\n🛡️  Test 9: Input sanitization (SQL injection attempt)")
    res = json.loads(search_hcp_tool.invoke({"query": "'; DROP TABLE hcps; --"}))
    assert_success(res, "Malicious input handled safely")
    assert len(res["data"]) == 0, "Should return 0 results, not crash"
    print(f"   Injection attempt safely returned 0 results")
    passed += 1

    # ── Summary ──
    print(f"\n{'=' * 60}")
    print(f"  RESULTS: {passed}/{total} tests passed")
    print(f"{'=' * 60}")

    if passed == total:
        print("  🎉 ALL TESTS PASSED!")
    else:
        print(f"  ⚠️  {total - passed} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
