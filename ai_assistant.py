"""
ai_assistant.py - CareerCraft Intelligent AI Placement Assistant
Provides smart conversational intelligence for students and placement coordinators:
1. Natural language query resolution over students and company drives.
2. Eligibility pre-screening and personalized skill gap advice.
3. Resume and interview readiness tips.
4. Robust matching against active registered students and companies.
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple
from student_manager import StudentManager
from company_manager import CompanyManager
from eligibility import check_eligibility


class PlacementAIAssistant:
    """
    Intelligent Assistant tailored for student placement readiness & queries.
    Demonstrates OOP, string manipulation, pattern matching, dictionaries, and list filtering.
    """

    def __init__(self, student_mgr: StudentManager, company_mgr: CompanyManager):
        self.student_mgr = student_mgr
        self.company_mgr = company_mgr

    def generate_response(self, user_query: str, selected_student_id: Optional[str] = None) -> str:
        """
        Processes user query in natural language and generates an insightful contextual reply.
        """
        q = user_query.strip().lower()

        if not q:
            return "Hello! I am your **CareerCraft AI Placement Assistant**. Ask me about eligibility, student stats, skill roadmaps, or company requirements!"

        # 1. Greetings
        tokens = re.findall(r"\w+", q)
        if any(tok in ["hello", "hi", "hey", "help"] for tok in tokens) or "who are you" in q or "what can you do" in q:
            return (
                "👋 **Hello! I am CareerCraft AI, your personal placement readiness advisor.**\n\n"
                "Here are some things you can ask me:\n"
                "- *'Is Rahul eligible for TechNova?'*\n"
                "- *'Which companies are currently hiring?'*\n"
                "- *'Who has the highest CGPA?'*\n"
                "- *'How can I improve my placement readiness for Python or Java roles?'*\n"
                "- *'List all students with zero backlogs.'*\n"
                "- *'Give me interview preparation and resume tips.'*"
            )

        # 2. Specific Eligibility Inquiries
        eligibility_match = self._handle_eligibility_query(q)
        if eligibility_match:
            return eligibility_match

        # 3. Statistical & comparative queries (Highest CGPA, Total counts, Branch breakdown)
        stats_match = self._handle_stats_query(q)
        if stats_match:
            return stats_match

        # 4. Questions about specific companies or requirements
        company_match = self._handle_company_query(q)
        if company_match:
            return company_match

        # 5. Career & Skill Roadmap advice (e.g. Java, Python, SQL, Web Dev, Cloud)
        career_advice = self._handle_career_advice(q)
        if career_advice:
            return career_advice

        # 6. Contextual Student Profile Advice (if a student is selected in session)
        if selected_student_id:
            stud_advice = self._handle_student_context(q, selected_student_id)
            if stud_advice:
                return stud_advice

        # 7. Interview & Resume Preparation tips
        if any(term in q for term in ["interview", "resume", "cv", "preparation", "tips", "crack"]):
            return self._get_interview_tips()

        # Fallback comprehensive response
        all_st = self.student_mgr.get_all_students()
        all_co = self.company_mgr.get_all_companies()
        sample_st = all_st[0].name if all_st else "a student"
        sample_co = all_co[0].company_name if all_co else "a company"

        return (
            "🤖 **CareerCraft Assistant Insight:**\n\n"
            f"I analyzed your query: *\"{user_query}\"*.\n\n"
            "Here is how I can assist you right now:\n"
            f"- **Active Students:** {len(all_st)} registered\n"
            f"- **Active Companies:** {len(all_co)} companies hiring\n\n"
            "Try asking questions like:\n"
            f"- *'Is {sample_st} eligible for {sample_co}?'*\n"
            f"- *'What are the requirements for {sample_co}?'*\n"
            "- *'Who has the highest CGPA?'*\n"
            "- *'How to prepare for campus placement interviews?'*"
        )

    def _match_student(self, query: str):
        """Find student matching query by full name, word-boundary partial name, or student ID."""
        all_students = self.student_mgr.get_all_students()
        for s in all_students:
            if re.search(rf"\b{re.escape(s.student_id.lower())}\b", query):
                return s
            if s.name.lower() in query:
                return s
            name_parts = [part.lower() for part in s.name.split() if len(part) >= 3]
            if any(re.search(rf"\b{re.escape(part)}\b", query) for part in name_parts):
                return s
        return None

    def _match_company(self, query: str):
        """Find company matching query by name or ID."""
        all_companies = self.company_mgr.get_all_companies()
        for c in all_companies:
            if c.company_id.lower() in query or c.company_name.lower() in query:
                return c
        return None

    def _handle_eligibility_query(self, query: str) -> Optional[str]:
        """Check if query is asking about student and company match."""
        all_students = self.student_mgr.get_all_students()
        all_companies = self.company_mgr.get_all_companies()

        matched_student = self._match_student(query)
        matched_company = self._match_company(query)

        if matched_student and matched_company:
            res = check_eligibility(matched_student, matched_company)
            if res["is_eligible"]:
                return (
                    f"🎉 **Yes, {matched_student.name} is ELIGIBLE for {matched_company.company_name} "
                    f"({matched_company.job_title})!**\n\n"
                    f"- **Student CGPA:** {matched_student.cgpa:.2f} (Required: ≥ {matched_company.min_cgpa:.2f})\n"
                    f"- **Branch:** {matched_student.branch} (Allowed: {', '.join(matched_company.eligible_branches)})\n"
                    f"- **Backlogs:** {matched_student.backlogs} (Max Allowed: {matched_company.max_backlogs})\n"
                    f"- **Graduation Year:** {matched_student.graduation_year} (Eligible: {', '.join(map(str, matched_company.eligible_graduation_years))})\n"
                    f"- **Matched Skills:** {', '.join(matched_student.skills)}\n\n"
                    f"✅ All criteria met. The student qualifies for this placement drive!"
                )
            else:
                reasons_text = "\n".join([f"❌ {r}" for r in res["reasons"]])
                missing_skills = f"\n- **Missing Skills:** {', '.join(res['missing_skills'])}" if res["missing_skills"] else ""
                return (
                    f"⚠️ **{matched_student.name} is currently NOT ELIGIBLE for {matched_company.company_name} "
                    f"({matched_company.job_title}).**\n\n"
                    f"**Identified Gaps:**\n{reasons_text}{missing_skills}\n\n"
                    f"💡 **AI Recommendation:** The candidate should focus on clearing backlogs or upskilling in "
                    f"{', '.join(res['missing_skills']) if res['missing_skills'] else 'the highlighted criteria'}."
                )

        if any(term in query for term in ["who is eligible", "eligible for", "show eligible", "list eligible"]) and matched_company:
            from eligibility import find_eligible_students
            eligible, ineligible = find_eligible_students(all_students, matched_company)
            if eligible:
                names = [f"• **{e['student']['name']}** ({e['student']['branch']}, CGPA: {e['student']['cgpa']})" for e in eligible]
                return (
                    f"📋 **Eligible candidates for {matched_company.company_name} ({len(eligible)} found):**\n\n"
                    + "\n".join(names)
                )
            else:
                return f"ℹ️ Currently, no registered students qualify for **{matched_company.company_name}**."

        return None

    def _handle_company_query(self, query: str) -> Optional[str]:
        """Handles inquiries about company criteria and requirements."""
        matched_company = self._match_company(query)
        if matched_company:
            c = matched_company
            return (
                f"🏢 **Recruitment Details for {c.company_name} ({c.company_id}):**\n\n"
                f"- **Role / Job Title:** {c.job_title}\n"
                f"- **Cutoff CGPA:** {c.min_cgpa:.2f}\n"
                f"- **Eligible Branches:** {', '.join(c.eligible_branches)}\n"
                f"- **Max Allowed Backlogs:** {c.max_backlogs}\n"
                f"- **Eligible Batches:** {', '.join(map(str, c.eligible_graduation_years))}\n"
                f"- **Mandatory Skills:** {', '.join(c.required_skills)}\n\n"
                f"💡 *Tip:* Ask *'Who is eligible for {c.company_name}?'* to see matching candidates!"
            )

        if "companies" in query or "openings" in query or "drives" in query or "hiring" in query:
            all_companies = self.company_mgr.get_all_companies()
            if not all_companies:
                return "ℹ️ No companies are currently registered."
            lines = [f"- **{c.company_name}** | Role: *{c.job_title}* | Min CGPA: {c.min_cgpa} | Skills: {', '.join(c.required_skills)}" for c in all_companies]
            return "💼 **Current Corporate Openings in Portal:**\n\n" + "\n".join(lines)

        return None

    def _handle_stats_query(self, query: str) -> Optional[str]:
        """Provides statistics such as highest CGPA, counts, department distributions."""
        all_students = self.student_mgr.get_all_students()

        if not all_students:
            return "No students are currently registered in the system."

        if any(term in query for term in ["highest cgpa", "top student", "topper", "best cgpa"]):
            top = max(all_students, key=lambda s: s.cgpa)
            return (
                f"🏆 **Top Academic Performer:**\n\n"
                f"- **Name:** {top.name} ({top.student_id})\n"
                f"- **CGPA:** {top.cgpa:.2f}\n"
                f"- **Branch:** {top.branch}\n"
                f"- **Technical Skills:** {', '.join(top.skills)}\n"
                f"- **Graduation Year:** {top.graduation_year}"
            )

        if any(term in query for term in ["zero backlogs", "no backlogs", "without backlog"]):
            clean_records = [s for s in all_students if s.backlogs == 0]
            names = [f"- {s.name} ({s.branch}, CGPA: {s.cgpa})" for s in clean_records]
            return f"🌟 **Students with Zero Active Backlogs ({len(clean_records)} candidates):**\n\n" + "\n".join(names)

        if "average cgpa" in query or "avg cgpa" in query:
            avg_val = sum(s.cgpa for s in all_students) / len(all_students)
            return f"📊 The institutional average CGPA across all {len(all_students)} registered students is **{avg_val:.2f} / 10.0**."

        if "how many students" in query or "student count" in query or "total students" in query:
            return f"👥 There are currently **{len(all_students)} students** registered across all departments in CareerCraft."

        return None

    def _handle_career_advice(self, query: str) -> Optional[str]:
        """Provides practical roadmaps for key technologies and domain skills."""
        skill_roadmaps = {
            "python": (
                "🐍 **Python Placement Preparation Roadmap:**\n\n"
                "1. **Core Language:** Data types, list/dict comprehensions, generators, decorators, OOP.\n"
                "2. **Data Structures & Algorithms:** Arrays, Hashmaps, Stacks/Queues, Binary Trees, Recursion.\n"
                "3. **Frameworks & Databases:** FastAPI or Django, SQLite/PostgreSQL, REST APIs.\n"
                "4. **Interview Standard Questions:** GIL, memory management, mutable vs immutable types."
            ),
            "java": (
                "☕ **Java Placement Preparation Roadmap:**\n\n"
                "1. **Core Java & OOP:** Polymorphism, Inheritance, Abstraction, Encapsulation, Interface vs Abstract Class.\n"
                "2. **Collections Framework:** ArrayList, LinkedList, HashMap internal working, ConcurrentHashMap.\n"
                "3. **Concurrency & JVM:** Multi-threading, Synchronization, Garbage Collection phases.\n"
                "4. **Enterprise / Backend:** Spring Boot basics, JDBC/Hibernate, writing clean REST controllers."
            ),
            "sql": (
                "🗄️ **SQL & Database Preparation Roadmap:**\n\n"
                "1. **Query Basics:** SELECT, WHERE, GROUP BY, HAVING, ORDER BY.\n"
                "2. **Advanced SQL:** INNER/LEFT/RIGHT/FULL JOINs, Subqueries, Common Table Expressions (CTEs).\n"
                "3. **Window Functions:** `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `LEAD()`, `LAG()`.\n"
                "4. **Database Design:** Normalization (1NF, 2NF, 3NF, BCNF), Indexing (B-Tree), ACID properties."
            ),
            "aws": (
                "☁️ **Cloud (AWS) Preparation Roadmap:**\n\n"
                "1. **Compute & Storage:** EC2 instances, S3 bucket storage classes, IAM roles & policies.\n"
                "2. **Networking & Security:** VPC, Subnets, Security Groups, NAT Gateways.\n"
                "3. **Serverless & Microservices:** AWS Lambda, API Gateway, DynamoDB basics.\n"
                "4. **Recommended Certification:** AWS Certified Cloud Practitioner or Solutions Architect Associate."
            )
        }

        for skill, roadmap in skill_roadmaps.items():
            if skill in query:
                return roadmap

        return None

    def _handle_student_context(self, query: str, student_id: str) -> Optional[str]:
        """Provides tailored advice for a specific student selected in the session."""
        student = self.student_mgr.find_by_id(student_id)
        if not student:
            return None

        if any(term in query for term in ["my profile", "my status", "am i ready", "my skills", "recommend"]):
            all_companies = self.company_mgr.get_all_companies()
            eligible_count = 0
            eligible_companies = []
            missing_skill_pool = set()

            for c in all_companies:
                res = check_eligibility(student, c)
                if res["is_eligible"]:
                    eligible_count += 1
                    eligible_companies.append(c.company_name)
                else:
                    for sk in res["missing_skills"]:
                        missing_skill_pool.add(sk)

            rec_text = ""
            if missing_skill_pool:
                rec_text = f"\n\n🎯 **Recommended Skills to Learn Next:** {', '.join(sorted(missing_skill_pool))}."

            return (
                f"👤 **Placement Readiness Evaluation for {student.name}:**\n\n"
                f"- **Academic Standing:** CGPA {student.cgpa:.2f} ({student.branch})\n"
                f"- **Backlog Status:** {student.backlogs} active backlogs\n"
                f"- **Current Skillset:** {', '.join(student.skills)}\n"
                f"- **Corporate Match:** Eligible for **{eligible_count} of {len(all_companies)}** active companies"
                f" ({', '.join(eligible_companies) if eligible_companies else 'None yet'})\n"
                f"{rec_text}"
            )

        return None

    def _get_interview_tips(self) -> str:
        """Returns structured campus interview & resume guidelines."""
        return (
            "🎯 **Top Campus Placement Preparation Strategy:**\n\n"
            "1. **Resume Format:**\n"
            "   - Limit to 1 clean page.\n"
            "   - Highlight GitHub / project deployment links.\n"
            "   - Quantify accomplishments (e.g. *'Improved query response by 35%'*).\n\n"
            "2. **Technical Rounds:**\n"
            "   - Practice 2 LeetCode easy/medium problems daily.\n"
            "   - Master time and space complexity ($O(n)$, $O(n \\log n)$, $O(1)$).\n"
            "   - Prepare in-depth walkthroughs for at least 2 key projects.\n\n"
            "3. **HR & Behavioral Round:**\n"
            "   - Use the **STAR** method (Situation, Task, Action, Result).\n"
            "   - Research the hiring company's core products and domain before the drive."
        )

    @staticmethod
    def is_generic_pitch(pitch_text: str) -> Tuple[bool, str]:
        """Blocks generic one-liners (e.g. 'please refer me') lacking proof or concrete ask."""
        cleaned = pitch_text.strip()
        if len(cleaned) < 50 or len(cleaned.splitlines()) < 2:
            return True, "Pitch is too short/generic. Include target role, 2-line proof of work, and one concrete ask."
        generic_phrases = ["please refer me", "any job", "kindly refer", "hi sir"]
        if len(cleaned) < 80 and any(p in cleaned.lower() for p in generic_phrases):
            return True, "Avoid generic one-liners. Specify your skills, project proof, and exact ask."
        return False, ""

    def draft_structured_request(
        self,
        student_id: str,
        company_id: str,
        ask_type: str = "referral",
        proof_link: str = "",
    ) -> Dict[str, Any]:
        """
        Builds a 3-part structured alumni request:
        1. Target role/company
        2. 2-line proof of work from student profile & eligibility
        3. One concrete ask
        """
        student = self.student_mgr.find_by_id(student_id)
        company = self.company_mgr.find_by_id(company_id)
        if not student or not company:
            return {"ok": False, "error": "Student or Company not found.", "pitch_text": ""}

        elig = check_eligibility(student, company)
        skills_str = ", ".join(student.skills[:4])
        proof_ref = f" (Proof: {proof_link.strip()})" if proof_link.strip() else ""

        part1 = f"Target Role: {company.job_title} at {company.company_name} ({company.company_id})"
        if elig["is_eligible"]:
            part2 = (
                f"Proof of Work: I am a {student.branch} ({student.graduation_year}) student with {student.cgpa:.2f} CGPA "
                f"and verified skills in {skills_str}, meeting all {len(elig['met'])} role criteria{proof_ref}."
            )
        else:
            gap_note = f"currently bridging {elig['cohort_key']}" if elig.get("cohort_key") else "actively upskilling"
            part2 = (
                f"Proof of Work: I am a {student.branch} ({student.graduation_year}) student with {student.cgpa:.2f} CGPA "
                f"and skills in {skills_str}, {gap_note}{proof_ref}."
            )

        ask_map = {
            "referral": f"Concrete Ask: Could you review my profile and consider referring me for {company.job_title}?",
            "resume_review": f"Concrete Ask: Could you share 2-3 quick bullet-point suggestions on my resume for {company.company_name}?",
            "mock_interview": f"Concrete Ask: Could we do a 15-minute mock screening for {company.job_title}?",
        }
        part3 = ask_map.get(ask_type, ask_map["referral"])
        pitch_text = f"{part1}\n\n{part2}\n\n{part3}"
        return {"ok": True, "pitch_text": pitch_text, "eligibility": elig}
