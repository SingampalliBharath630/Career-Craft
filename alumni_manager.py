"""
alumni_manager.py - Closed Campus / Alumni Pilot Manager.
Handles alumni opt-in profiles, student-alumni matching, 2-request cap,
contact masking until accepted, 7-day auto-expiry with cap refund, outcomes, and moderation flags.
"""

import json
import os
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, Tuple
from db_migrator import get_connection, DEFAULT_DB_PATH, run_pilot_migrations

ALLOWED_CAMPUS_DOMAINS = [
    d.strip().lower()
    for d in os.getenv("CAREERCRAFT_CAMPUS_DOMAINS", "college.edu,ac.in,edu.in,gmail.com").split(",")
    if d.strip()
]
PILOT_INVITE_CODE = os.getenv("CAREERCRAFT_PILOT_INVITE_CODE", "CAMPUS-PILOT-2026")
MAX_ACTIVE_STUDENT_REQUESTS = 2
REQUEST_TTL_DAYS = 7
VALID_OUTCOME_STAGES = ("no_reply", "review_done", "referred", "interview", "offer")


def verify_campus_gate(email: str, invite_code: str) -> Tuple[bool, str]:
    """Verifies closed campus pilot access via campus email domain or pilot invite code."""
    clean_code = invite_code.strip()
    clean_email = email.strip().lower()
    if clean_code and clean_code == PILOT_INVITE_CODE:
        return True, "Verified via campus pilot invite code."
    domain = clean_email.split("@")[-1] if "@" in clean_email else ""
    if domain and domain in ALLOWED_CAMPUS_DOMAINS:
        return True, f"Verified via campus domain (@{domain})."
    return False, "Access restricted: provide a valid campus email or pilot invite code."


class AlumniPilotManager:
    """Manages alumni profiles, referral requests, expiry/refunds, outcomes, and moderation."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        run_pilot_migrations(self.db_path)

    @staticmethod
    def _mask_email(email: str) -> str:
        if "@" not in email:
            return "***"
        local, domain = email.split("@", 1)
        masked_local = (local[0] + "***") if local else "***"
        return f"{masked_local}@{domain}"

    def upsert_alumni_profile(
        self,
        user_id: str,
        company_id: str,
        role_title: str,
        grad_year: int,
        help_tags: List[str],
        verified_campus_email: str,
        monthly_cap: int = 3,
        is_active: bool = True,
        actor_role: str = "alumni",
        actor_user_id: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[int]]:
        """Creates or updates an opt-in alumni profile (owner or admin only)."""
        role = str(actor_role or "").strip().lower()
        if role == "alumni":
            if actor_user_id is not None and actor_user_id.strip().lower() != user_id.strip().lower():
                return False, "Permission denied: alumni can only edit their own profile.", None
        elif role != "admin":
            return False, "Permission denied: only alumni owners or administrators can update alumni profiles.", None
        if monthly_cap < 1 or monthly_cap > 20:
            return False, "Monthly cap must be between 1 and 20.", None
        tags_json = json.dumps([t.strip() for t in help_tags if t.strip()])
        active_int = 1 if is_active else 0

        conn = get_connection(self.db_path)
        try:
            existing = conn.execute(
                "SELECT id FROM alumni_profiles WHERE user_id = ?", (user_id.strip(),)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE alumni_profiles
                    SET company_id = ?, role_title = ?, grad_year = ?, help_tags = ?,
                        monthly_cap = ?, is_active = ?, verified_campus_email = ?
                    WHERE id = ?
                    """,
                    (
                        company_id.strip(),
                        role_title.strip(),
                        int(grad_year),
                        tags_json,
                        int(monthly_cap),
                        active_int,
                        verified_campus_email.strip().lower(),
                        existing["id"],
                    ),
                )
                conn.commit()
                return True, "Alumni profile updated.", existing["id"]

            cur = conn.execute(
                """
                INSERT INTO alumni_profiles
                (user_id, company_id, role_title, grad_year, help_tags, monthly_cap, requests_used, is_active, verified_campus_email)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    user_id.strip(),
                    company_id.strip(),
                    role_title.strip(),
                    int(grad_year),
                    tags_json,
                    int(monthly_cap),
                    active_int,
                    verified_campus_email.strip().lower(),
                ),
            )
            conn.commit()
            return True, "Alumni profile created.", cur.lastrowid
        finally:
            conn.close()

    def set_alumni_quiet_toggle(self, alumni_id: int, is_active: bool, monthly_cap: Optional[int] = None) -> bool:
        """Toggles alumni availability (quiet mode) and optionally updates monthly_cap."""
        conn = get_connection(self.db_path)
        try:
            if monthly_cap is not None:
                conn.execute(
                    "UPDATE alumni_profiles SET is_active = ?, monthly_cap = ? WHERE id = ?",
                    (1 if is_active else 0, int(monthly_cap), int(alumni_id)),
                )
            else:
                conn.execute(
                    "UPDATE alumni_profiles SET is_active = ? WHERE id = ?",
                    (1 if is_active else 0, int(alumni_id)),
                )
            conn.commit()
            return True
        finally:
            conn.close()

    def get_available_alumni(self, company_id: Optional[str] = None, mask_contact: bool = True) -> List[Dict[str, Any]]:
        """Returns active alumni with remaining monthly capacity."""
        conn = get_connection(self.db_path)
        try:
            if company_id:
                rows = conn.execute(
                    """
                    SELECT * FROM alumni_profiles
                    WHERE is_active = 1 AND requests_used < monthly_cap AND company_id = ?
                    """,
                    (company_id.strip(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM alumni_profiles WHERE is_active = 1 AND requests_used < monthly_cap"
                ).fetchall()

            results = []
            for r in rows:
                d = dict(r)
                d["help_tags"] = json.loads(d.get("help_tags") or "[]")
                if mask_contact:
                    d["verified_campus_email"] = self._mask_email(d["verified_campus_email"])
                results.append(d)
            return results
        finally:
            conn.close()

    def expire_stale_requests(self, now: Optional[datetime] = None) -> int:
        """
        Auto-expires 'sent' requests past expires_at, refunds alumni requests_used,
        and frees the student's active request slot.
        """
        now_dt = now or datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        conn = get_connection(self.db_path)
        expired_count = 0
        try:
            stale = conn.execute(
                "SELECT id, alumni_id FROM referral_requests WHERE status = 'sent' AND expires_at < ?",
                (now_iso,),
            ).fetchall()
            for row in stale:
                conn.execute(
                    "UPDATE referral_requests SET status = 'expired' WHERE id = ?",
                    (row["id"],),
                )
                conn.execute(
                    "UPDATE alumni_profiles SET requests_used = MAX(0, requests_used - 1) WHERE id = ?",
                    (row["alumni_id"],),
                )
                expired_count += 1
            conn.commit()
            return expired_count
        finally:
            conn.close()

    def create_referral_request(
        self,
        student_id: str,
        alumni_id: int,
        company_id: str,
        vacancy_ref: str,
        ask_type: str,
        pitch_text: str,
        proof_link: str = "",
        now: Optional[datetime] = None,
    ) -> Tuple[bool, str, Optional[int]]:
        """
        Sends a structured referral/review request.
        Enforces max 2 active ('sent') requests per student and alumni monthly_cap.
        """
        self.expire_stale_requests(now=now)
        now_dt = now or datetime.now(timezone.utc)
        expires_dt = now_dt + timedelta(days=REQUEST_TTL_DAYS)

        conn = get_connection(self.db_path)
        try:
            active_cnt = conn.execute(
                "SELECT COUNT(*) AS cnt FROM referral_requests WHERE student_id = ? AND status = 'sent'",
                (student_id.strip(),),
            ).fetchone()["cnt"]
            if active_cnt >= MAX_ACTIVE_STUDENT_REQUESTS:
                return False, f"Limit reached: maximum {MAX_ACTIVE_STUDENT_REQUESTS} active requests allowed per student.", None

            alum = conn.execute(
                "SELECT id, is_active, requests_used, monthly_cap FROM alumni_profiles WHERE id = ?",
                (int(alumni_id),),
            ).fetchone()
            if not alum or not alum["is_active"]:
                return False, "Selected alumni is not currently active.", None
            if alum["requests_used"] >= alum["monthly_cap"]:
                return False, "Selected alumni has reached their monthly request cap.", None

            cur = conn.execute(
                """
                INSERT INTO referral_requests
                (student_id, alumni_id, company_id, vacancy_ref, ask_type, pitch_text, proof_link, status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'sent', ?, ?)
                """,
                (
                    student_id.strip(),
                    int(alumni_id),
                    company_id.strip(),
                    vacancy_ref.strip(),
                    ask_type.strip(),
                    pitch_text.strip(),
                    proof_link.strip(),
                    now_dt.isoformat(),
                    expires_dt.isoformat(),
                ),
            )
            conn.execute(
                "UPDATE alumni_profiles SET requests_used = requests_used + 1 WHERE id = ?",
                (int(alumni_id),),
            )
            conn.commit()
            return True, "Referral request sent.", cur.lastrowid
        finally:
            conn.close()

    def update_request_status(self, request_id: int, new_status: str) -> Tuple[bool, str]:
        """Transitions a request to accepted or declined."""
        if new_status not in ("accepted", "declined"):
            return False, "Invalid status transition."
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT id, status FROM referral_requests WHERE id = ?", (int(request_id),)).fetchone()
            if not row:
                return False, "Request not found."
            conn.execute("UPDATE referral_requests SET status = ? WHERE id = ?", (new_status, int(request_id)))
            conn.commit()
            return True, f"Request marked as {new_status}."
        finally:
            conn.close()

    def get_student_requests(self, student_id: str) -> List[Dict[str, Any]]:
        """Returns student's requests, masking alumni email unless status is 'accepted' or 'outcome_logged'."""
        self.expire_stale_requests()
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT r.*, a.user_id AS alumni_user_id, a.role_title AS alumni_role,
                       a.verified_campus_email AS alumni_email
                FROM referral_requests r
                JOIN alumni_profiles a ON r.alumni_id = a.id
                WHERE r.student_id = ?
                ORDER BY r.id DESC
                """,
                (student_id.strip(),),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                if d["status"] not in ("accepted", "outcome_logged"):
                    d["alumni_email"] = self._mask_email(d["alumni_email"])
                out.append(d)
            return out
        finally:
            conn.close()

    def get_alumni_requests(self, alumni_id: int) -> List[Dict[str, Any]]:
        """Returns incoming requests for an alumni mentor."""
        self.expire_stale_requests()
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM referral_requests WHERE alumni_id = ? ORDER BY id DESC",
                (int(alumni_id),),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def log_outcome(self, request_id: int, stage_reached: str, student_note: str = "") -> Tuple[bool, str]:
        """Logs a placement outcome and updates request status to outcome_logged."""
        if stage_reached not in VALID_OUTCOME_STAGES:
            return False, f"Invalid stage. Must be one of {VALID_OUTCOME_STAGES}."
        conn = get_connection(self.db_path)
        try:
            req = conn.execute("SELECT id FROM referral_requests WHERE id = ?", (int(request_id),)).fetchone()
            if not req:
                return False, "Referral request not found."
            conn.execute(
                "INSERT INTO outcomes (request_id, stage_reached, student_note, logged_at) VALUES (?, ?, ?, ?)",
                (int(request_id), stage_reached, student_note.strip(), datetime.now(timezone.utc).isoformat()),
            )
            conn.execute("UPDATE referral_requests SET status = 'outcome_logged' WHERE id = ?", (int(request_id),))
            conn.commit()
            return True, f"Outcome '{stage_reached}' logged."
        finally:
            conn.close()

    def opt_in_bridge_task(self, gap_key: str) -> bool:
        """Increments cohort_opt_in_count for a bridge task."""
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute(
                "UPDATE bridge_tasks SET cohort_opt_in_count = cohort_opt_in_count + 1 WHERE gap_key = ?",
                (gap_key.strip(),),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def flag_record(self, target_type: str, target_id: str, reporter_id: str, reason: str) -> bool:
        """1-click moderation flag hook."""
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "INSERT INTO moderation_flags (target_type, target_id, reporter_id, reason, created_at) VALUES (?, ?, ?, ?, ?)",
                (target_type.strip(), str(target_id), reporter_id.strip(), reason.strip(), datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def get_moderation_flags(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Returns recent moderation flags for admin review."""
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM moderation_flags ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
