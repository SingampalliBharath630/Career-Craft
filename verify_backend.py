"""
Unit tests / verification script for CareerCraft backend logic.
Validates Student, Company, StudentManager, CompanyManager, and Eligibility Checker.
"""
from student import Student
from company import Company
from student_manager import StudentManager
from company_manager import CompanyManager
from eligibility import check_eligibility, find_eligible_students
from ai_assistant import PlacementAIAssistant
import os

def test_all():
    print("=== Testing CareerCraft Core Functionality ===")

    # 1. Test Student validation & creation
    is_valid, errors = Student.validate_details(
        student_id="S999",
        name="Test Student",
        email="test@univ.edu",
        branch="CSE",
        cgpa="8.5",
        backlogs="0",
        skills="Java, python, JAVA , AWS",
        graduation_year="2027"
    )
    assert is_valid, f"Validation failed: {errors}"
    s = Student("S999", "Test Student", "test@univ.edu", "CSE", 8.5, 0, ["Java", "python", "JAVA", "AWS"], 2027)
    assert "Java" in s.skills and "AWS" in s.skills
    assert len([x for x in s.skills if x.lower() == "java"]) == 1, "Duplicate normalized skill found"
    print("[PASS] Student validation and skill normalization")

    # 2. Test Company validation & creation
    is_c_valid, c_errors = Company.validate_details(
        company_id="C999",
        company_name="TestCorp",
        job_title="Software Dev",
        min_cgpa="7.0",
        eligible_branches=["CSE", "it"],
        required_skills=["Java", "SQL"],
        max_backlogs="0",
        eligible_graduation_years=[2027]
    )
    assert is_c_valid, f"Company validation failed: {c_errors}"
    c = Company("C999", "TestCorp", "Software Dev", 7.0, ["CSE", "it"], ["Java", "SQL"], 0, [2027])
    assert "IT" in c.eligible_branches
    print("[PASS] Company validation and branch normalization")

    # 3. Test Eligibility cases
    technova = Company("C201", "TechNova", "Associate Software Engineer", 7.0, ["IT", "CSE"], ["Java", "SQL"], 0, [2027])

    rahul = Student("S101", "Rahul", "rahul@test.com", "IT", 8.5, 0, ["Java", "SQL"], 2027)
    res_rahul = check_eligibility(rahul, technova)
    assert res_rahul["is_eligible"] is True, "Rahul should be eligible"
    print("[PASS] Rahul eligibility verified: Eligible")

    priya = Student("S102", "Priya", "priya@test.com", "CSE", 6.8, 0, ["Java", "SQL"], 2027)
    res_priya = check_eligibility(priya, technova)
    assert res_priya["is_eligible"] is False, "Priya should be ineligible due to CGPA"
    print(f"[PASS] Priya eligibility verified: Ineligible ({res_priya['reasons']})")

    kiran = Student("S104", "Kiran", "kiran@test.com", "ECE", 8.2, 0, ["Java", "SQL"], 2027)
    res_kiran = check_eligibility(kiran, technova)
    assert res_kiran["is_eligible"] is False, "Kiran should be ineligible due to branch"
    print(f"[PASS] Kiran eligibility verified: Ineligible ({res_kiran['reasons']})")

    arjun = Student("S105", "Arjun", "arjun@test.com", "IT", 8.0, 1, ["Java", "SQL"], 2027)
    res_arjun = check_eligibility(arjun, technova)
    assert res_arjun["is_eligible"] is False, "Arjun should be ineligible due to backlogs"
    print(f"[PASS] Arjun eligibility verified: Ineligible ({res_arjun['reasons']})")

    # 4. Test StudentManager JSON persistence & sorting
    sm = StudentManager()
    assert len(sm.get_all_students()) >= 1
    sorted_cgpa = sm.sort_students(sort_by="cgpa", reverse=True)
    assert sorted_cgpa[0].cgpa >= sorted_cgpa[-1].cgpa
    print(f"[PASS] StudentManager loaded {len(sm.get_all_students())} students and sorted by CGPA correctly")

    # 5. Test CompanyManager JSON persistence
    cm = CompanyManager()
    assert len(cm.get_all_companies()) >= 1
    print(f"[PASS] CompanyManager loaded {len(cm.get_all_companies())} companies correctly")

    # 6. Test AI Placement Assistant
    ai = PlacementAIAssistant(sm, cm)
    resp = ai.generate_response("interview tips")
    assert "Resume" in resp or "STAR" in resp
    print("[PASS] AI Placement Assistant responded with valid guidance")

    # 7. Test Closed Campus / Alumni Pilot
    import tempfile
    from datetime import datetime, timedelta, timezone
    from db_migrator import run_pilot_migrations, get_connection
    from alumni_manager import AlumniPilotManager

    with tempfile.TemporaryDirectory() as tmpdir:
        pilot_db = os.path.join(tmpdir, "pilot_test.db")
        # Idempotent migration (run twice)
        t1 = run_pilot_migrations(pilot_db)
        t2 = run_pilot_migrations(pilot_db)
        assert t1 == t2 and "alumni_profiles" in t1
        print("[PASS] Idempotent SQLite pilot migration verified")

        # Bridge paths in eligibility
        no_sql_stud = Student("S888", "BridgeTest", "bridge@college.edu", "IT", 8.0, 0, ["Java"], 2027)
        elig_bridge = check_eligibility(no_sql_stud, technova)
        assert elig_bridge["is_eligible"] is False
        assert "skills" in elig_bridge["missing"]
        assert elig_bridge["cohort_key"] == "skill_gap:sql"
        assert elig_bridge["closest_bridge"] is not None
        print("[PASS] Explainable eligibility & bridge paths verified")

        # Alumni Pilot Manager: cap, masking, 2-request limit, 7-day expiry + refund, outcome
        am = AlumniPilotManager(db_path=pilot_db)
        ok_a, _, alum_id = am.upsert_alumni_profile(
            "alum_test", "C201", "Senior SWE", 2021, ["referral"], "alum.mentor@college.edu", monthly_cap=3, is_active=True
        )
        assert ok_a and alum_id is not None

        # Structured draft check
        is_gen, _ = ai.is_generic_pitch("please refer me")
        assert is_gen is True

        # Max 2 active requests per student
        now = datetime.now(timezone.utc)
        ok1, _, req1 = am.create_referral_request("S101", alum_id, "C201", "SWE", "referral", "Target: SWE\nProof: Java/SQL 8.5 CGPA\nAsk: Referral", now=now)
        ok2, _, req2 = am.create_referral_request("S101", alum_id, "C201", "SWE2", "resume_review", "Target: SWE2\nProof: Java/SQL 8.5 CGPA\nAsk: Review", now=now)
        ok3, msg3, _ = am.create_referral_request("S101", alum_id, "C201", "SWE3", "referral", "Target: SWE3\nProof: Java/SQL 8.5 CGPA\nAsk: Referral", now=now)
        assert ok1 and ok2 and not ok3
        print("[PASS] Max 2 active student requests enforced")

        # Contact masking before accepted
        reqs_before = am.get_student_requests("S101")
        assert "***@college.edu" in reqs_before[0]["alumni_email"]
        am.update_request_status(req1, "accepted")
        reqs_after = am.get_student_requests("S101")
        accepted_req = [r for r in reqs_after if r["id"] == req1][0]
        assert accepted_req["alumni_email"] == "alum.mentor@college.edu"
        print("[PASS] Alumni contact masking until accepted verified")

        # 7-day expiry + cap refund
        expired_cnt = am.expire_stale_requests(now=now + timedelta(days=8))
        assert expired_cnt == 1  # req2 was still 'sent', req1 was 'accepted'
        conn = get_connection(pilot_db)
        used = conn.execute("SELECT requests_used FROM alumni_profiles WHERE id = ?", (alum_id,)).fetchone()["requests_used"]
        conn.close()
        assert used == 1  # 2 sent - 1 refunded = 1
        print("[PASS] 7-day auto-expiry and monthly cap refund verified")

        # Outcome logging
        ok_out, _ = am.log_outcome(req1, "interview", "Cleared technical round 1")
        assert ok_out
        print("[PASS] Outcome logging verified")

        # 8. Role & Ownership Guards + Admin Audit Log
        from db_migrator import get_admin_audit_logs
        tmp_students = os.path.join(tmpdir, "students_rbac.json")
        tmp_companies = os.path.join(tmpdir, "companies_rbac.json")
        sm_rbac = StudentManager(filepath=tmp_students)
        sm_rbac.add_student(Student("S101", "Rahul", "rahul@college.edu", "IT", 8.5, 0, ["Java"], 2027))
        ok_self, _ = sm_rbac.update_student("S101", {"cgpa": 8.7}, actor_role="student", actor_user_id="S101")
        ok_other, _ = sm_rbac.update_student("S101", {"cgpa": 9.9}, actor_role="student", actor_user_id="S999")
        ok_alum_edit, _ = sm_rbac.update_student("S101", {"cgpa": 9.9}, actor_role="alumni", actor_user_id="alum_test")
        assert ok_self and not ok_other and not ok_alum_edit
        print("[PASS] Student self-only write ownership enforced")

        ok_alum_other, _, _ = am.upsert_alumni_profile(
            "alum_test", "C201", "SWE", 2021, ["referral"], "alum@college.edu", actor_role="alumni", actor_user_id="other_alum"
        )
        ok_stud_alum, _, _ = am.upsert_alumni_profile(
            "alum_test", "C201", "SWE", 2021, ["referral"], "alum@college.edu", actor_role="student", actor_user_id="S101"
        )
        assert not ok_alum_other and not ok_stud_alum
        print("[PASS] Alumni self-only write ownership enforced")

        cm_rbac = CompanyManager(filepath=tmp_companies, db_path=pilot_db)
        ok_non_admin_add, _ = cm_rbac.add_company(c, actor_role="student", actor_user_id="S101")
        ok_admin_add, _ = cm_rbac.add_company(c, actor_role="admin", actor_user_id="admin_01")
        ok_non_admin_upd, _ = cm_rbac.update_company("C999", {"min_cgpa": 5.0}, actor_role="alumni", actor_user_id="alum_test")
        ok_admin_upd, _ = cm_rbac.update_company("C999", {"min_cgpa": 7.5}, actor_role="admin", actor_user_id="admin_01")
        assert not ok_non_admin_add and ok_admin_add and not ok_non_admin_upd and ok_admin_upd
        proj = cm_rbac.get_company_public_projection("C999")
        assert proj == {"id": "C999", "name": "TestCorp", "pilot_active": True}
        logs = get_admin_audit_logs(limit=10, db_path=pilot_db)
        assert len(logs) >= 2 and {l["action"] for l in logs} >= {"create", "update"}
        print("[PASS] Admin-only company writes, public projection, and admin_audit_log verified")

        # 9. Admin Password Gate & Actor-Scoped Company Reads
        from unittest.mock import patch
        from auth_guard import verify_admin_password, unlock_admin_session, is_admin_authenticated, lock_admin_session

        with patch.dict(os.environ, {"CAREERCRAFT_ADMIN_PASSWORD": "", "ADMIN_PASSWORD": ""}):
            assert verify_admin_password("anything") is False
        with patch.dict(os.environ, {"CAREERCRAFT_ADMIN_PASSWORD": "StrongTestPassword!99"}):
            assert verify_admin_password("wrong") is False
            assert verify_admin_password("StrongTestPassword!99") is True
        fake_session = {}
        assert is_admin_authenticated(fake_session) is False
        unlock_admin_session(fake_session, "admin_01")
        assert is_admin_authenticated(fake_session) is True
        lock_admin_session(fake_session)
        assert is_admin_authenticated(fake_session) is False

        stud_view = cm_rbac.get_company_for_actor("C999", "student")
        adm_view = cm_rbac.get_company_for_actor("C999", "admin")
        assert stud_view == {"id": "C999", "name": "TestCorp", "pilot_active": True}
        assert adm_view is not None and "min_cgpa" in adm_view and "required_skills" in adm_view
        print("[PASS] Admin password gate, session lock/unlock, and actor-scoped company reads verified")

    print("\nALL BACKEND UNIT TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_all()
