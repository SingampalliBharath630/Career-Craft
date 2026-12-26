"""
db_migrator.py - Idempotent SQLite Schema Migration for CareerCraft Closed Campus / Alumni Pilot.
Preserves all existing tables in data/careercraft.db and adds pilot tables if missing.
"""

import os
import json
import sqlite3
from typing import List, Dict, Any

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "data", "careercraft.db")

DEFAULT_BRIDGE_TASKS: List[Dict[str, Any]] = [
    {
        "gap_key": "skill_gap:sql",
        "title": "SQL Joins, Aggregations & Window Functions Sprint",
        "estimated_hours": 4.0,
        "resource_url": "https://sqlbolt.com/",
        "cohort_opt_in_count": 12,
    },
    {
        "gap_key": "skill_gap:python",
        "title": "Python Data Structures & OOP Placement Prep",
        "estimated_hours": 6.0,
        "resource_url": "https://docs.python.org/3/tutorial/",
        "cohort_opt_in_count": 18,
    },
    {
        "gap_key": "skill_gap:java",
        "title": "Core Java Collections & Spring Boot Basics",
        "estimated_hours": 8.0,
        "resource_url": "https://dev.java/learn/",
        "cohort_opt_in_count": 15,
    },
    {
        "gap_key": "skill_gap:aws",
        "title": "AWS Cloud Practitioner Core Services Lab",
        "estimated_hours": 5.0,
        "resource_url": "https://aws.amazon.com/training/",
        "cohort_opt_in_count": 9,
    },
    {
        "gap_key": "academic:cgpa_buffer",
        "title": "High-Impact Project Portfolio to Offset CGPA Cutoff",
        "estimated_hours": 10.0,
        "resource_url": "https://github.com/topics/portfolio-project",
        "cohort_opt_in_count": 7,
    },
]


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Returns a SQLite connection with row_factory enabled."""
    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def run_pilot_migrations(db_path: str = DEFAULT_DB_PATH, seed_bridges: bool = True) -> List[str]:
    """
    Idempotently creates the 4 Closed Campus / Alumni Pilot tables (plus moderation_flags).
    Returns list of table names ensured.
    """
    ensured_tables = [
        "alumni_profiles",
        "referral_requests",
        "bridge_tasks",
        "outcomes",
        "moderation_flags",
    ]
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS alumni_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                company_id TEXT NOT NULL,
                role_title TEXT NOT NULL,
                grad_year INTEGER NOT NULL,
                help_tags TEXT NOT NULL DEFAULT '[]',
                monthly_cap INTEGER NOT NULL DEFAULT 3,
                requests_used INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                verified_campus_email TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS referral_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                alumni_id INTEGER NOT NULL,
                company_id TEXT NOT NULL,
                vacancy_ref TEXT NOT NULL DEFAULT '',
                ask_type TEXT NOT NULL DEFAULT 'referral',
                pitch_text TEXT NOT NULL,
                proof_link TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'draft',
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (alumni_id) REFERENCES alumni_profiles(id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS bridge_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                gap_key TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                estimated_hours REAL NOT NULL DEFAULT 4.0,
                resource_url TEXT NOT NULL DEFAULT '',
                cohort_opt_in_count INTEGER NOT NULL DEFAULT 0
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS outcomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                stage_reached TEXT NOT NULL,
                student_note TEXT NOT NULL DEFAULT '',
                logged_at TEXT NOT NULL,
                FOREIGN KEY (request_id) REFERENCES referral_requests(id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS moderation_flags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_type TEXT NOT NULL,
                target_id TEXT NOT NULL,
                reporter_id TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        if seed_bridges:
            for task in DEFAULT_BRIDGE_TASKS:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO bridge_tasks (gap_key, title, estimated_hours, resource_url, cohort_opt_in_count)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        task["gap_key"],
                        task["title"],
                        task["estimated_hours"],
                        task["resource_url"],
                        task["cohort_opt_in_count"],
                    ),
                )

        conn.commit()
    finally:
        conn.close()

    return ensured_tables


if __name__ == "__main__":
    tables = run_pilot_migrations()
    print("Idempotent pilot migration complete. Tables ensured:", tables)
