import streamlit as st
import pandas as pd
from student import Student
from company import Company
from student_manager import StudentManager
from company_manager import CompanyManager
from eligibility import check_eligibility, find_eligible_students
from ai_assistant import PlacementAIAssistant
from alumni_manager import AlumniPilotManager, verify_campus_gate, VALID_OUTCOME_STAGES
from db_migrator import get_admin_audit_logs
from auth_guard import (
    verify_admin_password,
    is_admin_authenticated,
    unlock_admin_session,
    lock_admin_session,
    get_configured_admin_password,
)

# Set page configuration
st.set_page_config(
    page_title="CareerCraft – Student Placement Readiness Portal",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for modern, clean, responsive UI
st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }
    .main-title {
        font-size: 2.15rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(90deg, #1E3A8A 0%, #4F46E5 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.25rem;
    }
    .sub-title {
        font-size: 1rem;
        color: #475569;
        margin-bottom: 1.5rem;
    }
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 14px rgba(15, 23, 42, 0.08);
    }
    [data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.15s ease;
    }
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 18px;
        text-align: center;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    }
    .badge-eligible {
        background-color: #ECFDF5;
        color: #065F46;
        border: 1px solid #A7F3D0;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-ineligible {
        background-color: #FEF2F2;
        color: #991B1B;
        border: 1px solid #FECACA;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    div[data-testid="stExpander"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    @media (max-width: 768px) {
        .block-container {
            padding-top: 1rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }
        .main-title {
            font-size: 1.55rem;
        }
        .sub-title {
            font-size: 0.92rem;
            margin-bottom: 1rem;
        }
        [data-testid="stMetric"] {
            padding: 12px 14px;
        }
        [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }
    }
</style>
""", unsafe_allow_html=True)


def init_managers():
    """Initialize StudentManager and CompanyManager in session state for responsive updates."""
    if "student_mgr" not in st.session_state:
        st.session_state.student_mgr = StudentManager()
    if "company_mgr" not in st.session_state:
        st.session_state.company_mgr = CompanyManager()
    if "alumni_mgr" not in st.session_state:
        st.session_state.alumni_mgr = AlumniPilotManager()
    if "ai_assistant" not in st.session_state:
        st.session_state.ai_assistant = PlacementAIAssistant(
            st.session_state.student_mgr, st.session_state.company_mgr
        )
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "👋 **Hello! I am your CareerCraft AI Placement Assistant.**\n\n"
                    "I can answer queries about student eligibility, corporate cutoffs, "
                    "department statistics, missing skills, and interview tips.\n\n"
                    "Try asking:\n"
                    "- *'Is [Student Name] eligible for [Company]?'*\n"
                    "- *'Which companies are currently hiring?'*\n"
                    "- *'Who has the highest CGPA?'*\n"
                    "- *'Give me tips to crack technical placement interviews.'*"
                )
            }
        ]


init_managers()
student_mgr: StudentManager = st.session_state.student_mgr
company_mgr: CompanyManager = st.session_state.company_mgr
alumni_mgr: AlumniPilotManager = st.session_state.alumni_mgr
ai_assistant: PlacementAIAssistant = st.session_state.ai_assistant

# Sidebar Navigation (offline-safe header)
st.sidebar.markdown("## 🎓 CareerCraft Portal")
st.sidebar.caption("Student Placement Readiness System")

portal_mode = st.sidebar.radio("Portal Mode", ["🎓 Student Portal", "🏛️ Admin Portal"], index=0)

if portal_mode == "🏛️ Admin Portal":
    if not is_admin_authenticated(st.session_state):
        st.markdown('<div class="main-title">🏛️ Admin Portal Login</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Enter the administrator password to manage companies, students, and audit logs.</div>', unsafe_allow_html=True)
        if not get_configured_admin_password():
            st.warning("⚠️ `CAREERCRAFT_ADMIN_PASSWORD` (or `ADMIN_PASSWORD`) is not set in this environment. Admin login is locked (fail-closed).")
        with st.form("admin_portal_login_form"):
            adm_user = st.text_input("Admin User ID", value="admin")
            adm_pass = st.text_input("Admin Password *", type="password")
            if st.form_submit_button("🔓 Unlock Admin Portal", use_container_width=True):
                if verify_admin_password(adm_pass):
                    unlock_admin_session(st.session_state, admin_user_id=adm_user)
                    st.success("✅ Admin Portal unlocked.")
                    st.rerun()
                else:
                    st.error("❌ Invalid admin password (or env var not configured).")
        with st.expander("🔑 Forgot Admin Password?"):
            st.markdown(
                "For security, the admin password is never hardcoded in the app. "
                "To reset it, update the `CAREERCRAFT_ADMIN_PASSWORD` secret:\n\n"
                "**On Streamlit Cloud:**\n"
                "1. Open **Manage app → Settings → Secrets**.\n"
                "2. Update `CAREERCRAFT_ADMIN_PASSWORD = \"YourNewStrongPassword\"` and click **Save**.\n"
                "3. Reboot the app and log in with the new password.\n\n"
                "**Locally (Windows PowerShell):**\n"
                "```powershell\n"
                "$env:CAREERCRAFT_ADMIN_PASSWORD = \"YourNewStrongPassword\"\n"
                "streamlit run app.py\n"
                "```"
            )
        st.stop()

    actor_role = "admin"
    actor_user_id = st.session_state.get("admin_user_id", "admin")
    st.sidebar.success(f"🛡️ Admin: **{actor_user_id}**")
    if st.sidebar.button("🔒 Lock Admin Portal", use_container_width=True):
        lock_admin_session(st.session_state)
        st.rerun()

    nav_options = [
        "📊 Dashboard",
        "➕ Add Student",
        "👥 View Students",
        "🔍 Search & Update Student",
        "🗑️ Delete Student",
        "🏢 Add Company Job Requirement",
        "💼 View Companies",
        "🎯 Check Individual Eligibility",
        "📋 Eligible Candidates for Job",
        "🔎 Filter & Sort Students",
        "🤖 AI Placement Assistant",
        "🤝 Closed Campus / Alumni Pilot",
        "💾 Data Management & Reload",
    ]
else:
    actor_role = "student"
    st.session_state["role"] = "student"
    actor_user_id = st.sidebar.text_input("Your Student ID", value=st.session_state.get("student_scope_id", "24311A1201")).strip()
    st.session_state["student_scope_id"] = actor_user_id
    nav_options = [
        "👤 My Profile & Skills",
        "🤝 Closed Campus / Alumni Pilot",
        "🎯 Check Individual Eligibility",
        "🤖 AI Placement Assistant",
    ]

menu = st.sidebar.radio("Navigate", nav_options, index=0)

st.sidebar.markdown("---")
st.sidebar.info("💡 **Tech Stack**: Python 3, Streamlit, JSON Storage, OOP, Built-in Collections.")


# Helper to convert student list to formatted dataframe
def students_to_dataframe(students):
    if not students:
        return pd.DataFrame()
    data = []
    for s in students:
        data.append({
            "Student ID": s.student_id,
            "Name": s.name,
            "Email": s.email,
            "Branch": s.branch,
            "CGPA": f"{s.cgpa:.2f}",
            "Backlogs": s.backlogs,
            "Graduation Year": s.graduation_year,
            "Skills": ", ".join(s.skills)
        })
    return pd.DataFrame(data)


# Helper to convert company list to formatted dataframe
def companies_to_dataframe(companies):
    if not companies:
        return pd.DataFrame()
    data = []
    for c in companies:
        data.append({
            "Company ID": c.company_id,
            "Company Name": c.company_name,
            "Job Title": c.job_title,
            "Min CGPA": f"{c.min_cgpa:.2f}",
            "Eligible Branches": ", ".join(c.eligible_branches),
            "Max Backlogs": c.max_backlogs,
            "Graduation Batches": ", ".join(map(str, c.eligible_graduation_years)),
            "Required Skills": ", ".join(c.required_skills)
        })
    return pd.DataFrame(data)


# ==========================================
# 0. STUDENT SELF-ONLY PROFILE & SKILLS
# ==========================================
if menu == "👤 My Profile & Skills":
    st.markdown('<div class="main-title">👤 My Profile & Skills</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Create or update only your own student profile, academic metrics, and skills.</div>', unsafe_allow_html=True)

    existing_me = student_mgr.find_by_id(actor_user_id) if actor_user_id else None
    save_feedback = None
    with st.form("student_self_profile_form"):
        c1, c2 = st.columns(2)
        with c1:
            form_student_id = st.text_input("Student ID *", value=actor_user_id, placeholder="e.g. 24311A1201").strip()
            s_name = st.text_input("Full Name *", value=existing_me.name if existing_me else "")
            s_email = st.text_input("Email Address *", value=existing_me.email if existing_me else "")
            b_list = ["CSE", "CS", "IT", "ECE", "EEE", "MECH", "CIVIL", "DS", "AIML"]
            b_idx = b_list.index(existing_me.branch) if (existing_me and existing_me.branch in b_list) else 0
            s_branch = st.selectbox("Branch *", b_list, index=b_idx)
        with c2:
            s_cgpa = st.number_input("CGPA *", 0.0, 10.0, float(existing_me.cgpa) if existing_me else 7.5, 0.01)
            s_backlogs = st.number_input("Active Backlogs *", 0, 20, int(existing_me.backlogs) if existing_me else 0, 1)
            y_list = [2024, 2025, 2026, 2027, 2028]
            y_idx = y_list.index(existing_me.graduation_year) if (existing_me and existing_me.graduation_year in y_list) else 2
            s_year = st.selectbox("Graduation Year *", y_list, index=y_idx)
            s_skills = st.text_input("Skills (comma-separated) *", value=", ".join(existing_me.skills) if existing_me else "")

        submitted_me = st.form_submit_button("💾 Save My Profile", use_container_width=True)

    if submitted_me:
        is_valid, errs = Student.validate_details(
            form_student_id, s_name, s_email, s_branch, s_cgpa, s_backlogs, s_skills, s_year
        )
        if not is_valid:
            for e in errs:
                st.error(f"❌ {e}")
        else:
            target_student = student_mgr.find_by_id(form_student_id)
            st.session_state["student_scope_id"] = form_student_id
            if target_student:
                ok, msg = student_mgr.update_student(
                    form_student_id,
                    {
                        "name": s_name,
                        "email": s_email,
                        "branch": s_branch,
                        "cgpa": s_cgpa,
                        "backlogs": s_backlogs,
                        "graduation_year": s_year,
                        "skills": s_skills,
                    },
                    actor_role="student",
                    actor_user_id=form_student_id,
                )
            else:
                ok, msg = student_mgr.add_student(
                    Student(form_student_id, s_name, s_email, s_branch, s_cgpa, s_backlogs, s_skills, s_year)
                )
            if ok:
                st.success(f"✅ {msg}")
            else:
                st.error(f"❌ {msg}")


# ==========================================
# 1. DASHBOARD
# ==========================================
elif menu == "📊 Dashboard":
    st.markdown('<div class="main-title">Placement Readiness Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Overview of registered students, active corporate hiring requirements, and live qualification metrics.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    all_companies = company_mgr.get_all_companies()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Students", len(all_students))
    with col2:
        st.metric("Total Companies", len(all_companies))
    with col3:
        st.metric("Active Openings", len(all_companies))
    with col4:
        # Calculate average CGPA
        avg_cgpa = (sum(s.cgpa for s in all_students) / len(all_students)) if all_students else 0.0
        st.metric("Average CGPA", f"{avg_cgpa:.2f}")

    st.markdown("---")

    # Quick Job Eligibility Snapshot
    st.subheader("🎯 Live Job Eligibility Match Counter")
    if all_companies:
        company_options = {f"{c.company_name} - {c.job_title} ({c.company_id})": c for c in all_companies}
        selected_company_key = st.selectbox("Select Company Requirement to inspect eligibility pool:", list(company_options.keys()))
        selected_company = company_options[selected_company_key]

        eligible, ineligible = find_eligible_students(all_students, selected_company)

        snap1, snap2, snap3 = st.columns(3)
        with snap1:
            st.metric("Eligible Candidates", len(eligible), delta=f"{len(eligible)} qualified")
        with snap2:
            st.metric("Ineligible Candidates", len(ineligible), delta=f"-{len(ineligible)} disqualified", delta_color="inverse")
        with snap3:
            ratio = (len(eligible) / len(all_students) * 100) if all_students else 0.0
            st.metric("Eligibility Rate", f"{ratio:.1f}%")

        if eligible:
            st.write("##### Quick view of eligible candidates:")
            eligible_studs = [Student.from_dict(item["student"]) for item in eligible]
            st.dataframe(students_to_dataframe(eligible_studs), use_container_width=True)
        else:
            st.warning("No students currently meet all the criteria for this role.")
    else:
        st.info("No companies registered yet. Add company requirements from the sidebar.")

    # High level statistics
    st.markdown("---")
    c_left, c_right = st.columns(2)
    with c_left:
        st.write("##### Branch-wise Student Distribution")
        if all_students:
            branch_counts = {}
            for s in all_students:
                branch_counts[s.branch] = branch_counts.get(s.branch, 0) + 1
            st.bar_chart(pd.DataFrame(list(branch_counts.items()), columns=["Branch", "Students"]).set_index("Branch"))
        else:
            st.write("No student records available.")
    with c_right:
        st.write("##### Graduation Year Distribution")
        if all_students:
            year_counts = {}
            for s in all_students:
                year_counts[str(s.graduation_year)] = year_counts.get(str(s.graduation_year), 0) + 1
            st.bar_chart(pd.DataFrame(list(year_counts.items()), columns=["Graduation Year", "Students"]).set_index("Graduation Year"))
        else:
            st.write("No student records available.")


# ==========================================
# 2. ADD STUDENT
# ==========================================
elif menu == "➕ Add Student":
    st.markdown('<div class="main-title">Register New Student</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Enter academic, personal, and technical skill records for placement tracking.</div>', unsafe_allow_html=True)

    with st.form("add_student_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            student_id = st.text_input("Student ID *", placeholder="e.g. S108").strip()
            name = st.text_input("Full Name *", placeholder="e.g. Aditi Sharma").strip()
            email = st.text_input("Email Address *", placeholder="e.g. aditi.sharma@example.com").strip()
            branch = st.selectbox("Department / Branch *", ["CSE", "CS", "IT", "ECE", "EEE", "MECH", "CIVIL", "DS", "AIML"])

        with c2:
            cgpa = st.number_input("CGPA (0.0 to 10.0) *", min_value=0.0, max_value=10.0, value=7.50, step=0.01)
            backlogs = st.number_input("Active Backlogs *", min_value=0, max_value=20, value=0, step=1)
            graduation_year = st.selectbox("Graduation Year *", [2024, 2025, 2026, 2027, 2028], index=2)
            skills = st.text_input("Technical Skills (comma-separated) *", placeholder="e.g. Java, Python, SQL, Docker")

        submitted = st.form_submit_button("Save Student Record", use_container_width=True)

        if submitted:
            is_valid, error_msgs = Student.validate_details(
                student_id, name, email, branch, cgpa, backlogs, skills, graduation_year
            )
            if not is_valid:
                for err in error_msgs:
                    st.error(f"❌ {err}")
            else:
                new_student = Student(
                    student_id=student_id,
                    name=name,
                    email=email,
                    branch=branch,
                    cgpa=cgpa,
                    backlogs=backlogs,
                    skills=skills,
                    graduation_year=graduation_year
                )
                success, msg = student_mgr.add_student(new_student)
                if success:
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ {msg}")


# ==========================================
# 3. VIEW STUDENTS
# ==========================================
elif menu == "👥 View Students":
    st.markdown('<div class="main-title">Student Directory</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">View all registered students in the CareerCraft system.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    if all_students:
        st.write(f"Showing **{len(all_students)}** registered students:")
        df = students_to_dataframe(all_students)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No students found. Use 'Add Student' to register candidates.")


# ==========================================
# 4. SEARCH & UPDATE STUDENT
# ==========================================
elif menu == "🔍 Search & Update Student":
    st.markdown('<div class="main-title">Search & Update Student</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Lookup by Student ID or Name and update academic profile details.</div>', unsafe_allow_html=True)

    search_query = st.text_input("Search student by ID or Name:", placeholder="Type name or ID (e.g. Rahul or S101)...")
    matching_students = student_mgr.search_students(search_query) if search_query else student_mgr.get_all_students()

    if matching_students:
        student_map = {f"{s.student_id} - {s.name} ({s.branch}, CGPA: {s.cgpa})": s for s in matching_students}
        selected_key = st.selectbox("Select Student to edit:", list(student_map.keys()))
        selected_student = student_map[selected_key]

        st.markdown("#### Edit Details:")
        with st.form("update_student_form"):
            col1, col2 = st.columns(2)
            with col1:
                st.text_input("Student ID (Read-only)", value=selected_student.student_id, disabled=True)
                new_name = st.text_input("Full Name", value=selected_student.name)
                new_email = st.text_input("Email Address", value=selected_student.email)
                branch_list = ["CSE", "CS", "IT", "ECE", "EEE", "MECH", "CIVIL", "DS", "AIML"]
                current_b_idx = branch_list.index(selected_student.branch) if selected_student.branch in branch_list else 0
                new_branch = st.selectbox("Branch / Department", branch_list, index=current_b_idx)

            with col2:
                new_cgpa = st.number_input("CGPA", min_value=0.0, max_value=10.0, value=float(selected_student.cgpa), step=0.01)
                new_backlogs = st.number_input("Active Backlogs", min_value=0, max_value=20, value=int(selected_student.backlogs), step=1)
                year_list = [2024, 2025, 2026, 2027, 2028]
                current_y_idx = year_list.index(selected_student.graduation_year) if selected_student.graduation_year in year_list else 2
                new_year = st.selectbox("Graduation Year", year_list, index=current_y_idx)
                new_skills_str = st.text_input("Technical Skills (comma-separated)", value=", ".join(selected_student.skills))

            update_btn = st.form_submit_button("Update Student Record", use_container_width=True)
            if update_btn:
                is_valid, errs = Student.validate_details(
                    selected_student.student_id, new_name, new_email, new_branch, new_cgpa, new_backlogs, new_skills_str, new_year
                )
                if not is_valid:
                    for err in errs:
                        st.error(f"❌ {err}")
                else:
                    success, msg = student_mgr.update_student(
                        selected_student.student_id,
                        {
                            "name": new_name,
                            "email": new_email,
                            "branch": new_branch,
                            "cgpa": new_cgpa,
                            "backlogs": new_backlogs,
                            "graduation_year": new_year,
                            "skills": new_skills_str
                        }
                    )
                    if success:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
    else:
        st.warning("No students matched your search query.")


# ==========================================
# 5. DELETE STUDENT
# ==========================================
elif menu == "🗑️ Delete Student":
    st.markdown('<div class="main-title">Delete Student Record</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Safely remove a student profile and commit changes immediately.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    if all_students:
        options = {f"{s.student_id} - {s.name} ({s.branch}, CGPA: {s.cgpa})": s.student_id for s in all_students}
        selected_label = st.selectbox("Choose student to remove:", list(options.keys()))
        target_id = options[selected_label]

        st.warning(f"⚠️ Are you sure you want to delete **{selected_label}**? This action will permanently update `students.json`.")
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Confirm Delete", type="primary"):
                success, msg = student_mgr.delete_student(target_id)
                if success:
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
    else:
        st.info("No students available to delete.")


# ==========================================
# 6. ADD COMPANY JOB REQUIREMENT
# ==========================================
elif menu == "🏢 Add Company Job Requirement":
    st.markdown('<div class="main-title">Add Company & Job Criteria</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Configure recruitment eligibility parameters for corporate partners.</div>', unsafe_allow_html=True)

    with st.form("add_company_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            company_id = st.text_input("Company ID *", placeholder="e.g. C204").strip()
            company_name = st.text_input("Company Name *", placeholder="e.g. Infosys / Google").strip()
            job_title = st.text_input("Job Title *", placeholder="e.g. Systems Engineer").strip()
            min_cgpa = st.number_input("Minimum CGPA Required *", min_value=0.0, max_value=10.0, value=7.0, step=0.01)

        with c2:
            max_backlogs = st.number_input("Maximum Permitted Active Backlogs *", min_value=0, max_value=10, value=0, step=1)
            branches_str = st.text_input("Eligible Branches (comma-separated) *", placeholder="e.g. CSE, IT, ECE", value="CSE, IT")
            grad_years_str = st.text_input("Eligible Graduation Years (comma-separated) *", placeholder="e.g. 2026, 2027", value="2027")
            skills_str = st.text_input("Required Mandatory Technical Skills (comma-separated) *", placeholder="e.g. Java, SQL, Python")

        submitted = st.form_submit_button("Save Company Requirement", use_container_width=True)
        if submitted:
            is_valid, errs = Company.validate_details(
                company_id, company_name, job_title, min_cgpa, branches_str, skills_str, max_backlogs, grad_years_str
            )
            if not is_valid:
                for err in errs:
                    st.error(f"❌ {err}")
            else:
                new_company = Company(
                    company_id=company_id,
                    company_name=company_name,
                    job_title=job_title,
                    min_cgpa=min_cgpa,
                    eligible_branches=branches_str,
                    required_skills=skills_str,
                    max_backlogs=max_backlogs,
                    eligible_graduation_years=grad_years_str
                )
                success, msg = company_mgr.add_company(new_company)
                if success:
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ {msg}")


# ==========================================
# 7. VIEW COMPANIES
# ==========================================
elif menu == "💼 View Companies":
    st.markdown('<div class="main-title">Company Job Openings</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">View all registered corporate requirements and eligibility benchmarks.</div>', unsafe_allow_html=True)

    all_companies = company_mgr.get_all_companies()
    if all_companies:
        st.write(f"Showing **{len(all_companies)}** company job openings:")
        df = companies_to_dataframe(all_companies)
        st.dataframe(df, use_container_width=True)

        st.markdown("---")
        st.subheader("Manage Existing Company Requirements")
        comp_map = {f"{c.company_name} - {c.job_title} ({c.company_id})": c for c in all_companies}
        sel_c_label = st.selectbox("Select Company to modify or delete:", list(comp_map.keys()))
        target_company = comp_map[sel_c_label]

        action_col1, action_col2 = st.columns(2)
        with action_col1:
            with st.expander("✏️ Edit Requirement Details"):
                with st.form("edit_company_form"):
                    e_name = st.text_input("Company Name", value=target_company.company_name)
                    e_title = st.text_input("Job Title", value=target_company.job_title)
                    e_min_cgpa = st.number_input("Min CGPA", min_value=0.0, max_value=10.0, value=float(target_company.min_cgpa), step=0.01)
                    e_backlogs = st.number_input("Max Backlogs", min_value=0, max_value=10, value=int(target_company.max_backlogs))
                    e_branches = st.text_input("Eligible Branches", value=", ".join(target_company.eligible_branches))
                    e_years = st.text_input("Graduation Years", value=", ".join(map(str, target_company.eligible_graduation_years)))
                    e_skills = st.text_input("Required Skills", value=", ".join(target_company.required_skills))

                    if st.form_submit_button("Update Requirement"):
                        is_v, c_errs = Company.validate_details(target_company.company_id, e_name, e_title, e_min_cgpa, e_branches, e_skills, e_backlogs, e_years)
                        if not is_v:
                            for err in c_errs:
                                st.error(err)
                        else:
                            company_mgr.update_company(target_company.company_id, {
                                "company_name": e_name,
                                "job_title": e_title,
                                "min_cgpa": e_min_cgpa,
                                "max_backlogs": e_backlogs,
                                "eligible_branches": e_branches,
                                "eligible_graduation_years": e_years,
                                "required_skills": e_skills
                            }, actor_role=actor_role, actor_user_id=actor_user_id)
                            st.success("Updated successfully!")
                            st.rerun()

        with action_col2:
            with st.expander("🗑️ Delete Company Requirement"):
                st.write(f"Delete **{target_company.company_name} - {target_company.job_title}**?")
                if st.button("Confirm Company Delete", type="primary"):
                    company_mgr.delete_company(target_company.company_id)
                    st.success("Deleted successfully!")
                    st.rerun()

    else:
        st.info("No companies found. Use 'Add Company Job Requirement' to create entries.")


# ==========================================
# 8. CHECK INDIVIDUAL ELIGIBILITY
# ==========================================
elif menu == "🎯 Check Individual Eligibility":
    st.markdown('<div class="main-title">Individual Eligibility Evaluation</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Detailed diagnostic breakdown testing a specific student against a specific job opening.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    all_companies = company_mgr.get_all_companies()

    if not all_students:
        st.warning("Please add student records first.")
    elif not all_companies:
        st.warning("Please add company job requirements first.")
    else:
        col_s, col_c = st.columns(2)
        with col_s:
            s_options = {f"{s.name} ({s.student_id}, {s.branch})": s for s in all_students}
            selected_student_key = st.selectbox("Select Student:", list(s_options.keys()))
            selected_student = s_options[selected_student_key]

        with col_c:
            c_options = {f"{c.company_name} - {c.job_title}": c for c in all_companies}
            selected_company_key = st.selectbox("Select Company Requirement:", list(c_options.keys()))
            selected_company = c_options[selected_company_key]

        st.markdown("---")

        # Evaluate eligibility dynamically using check_eligibility function
        eval_result = check_eligibility(selected_student, selected_company)
        is_eligible = eval_result["is_eligible"]
        reasons = eval_result["reasons"]
        missing_skills = eval_result["missing_skills"]
        criteria = eval_result["criteria_results"]

        # Display Eligibility Banner
        if is_eligible:
            st.success(f"🎉 **ELIGIBLE**: {selected_student.name} meets all placement requirements for **{selected_company.company_name} - {selected_company.job_title}**!")
        else:
            st.error(f"🚫 **NOT ELIGIBLE**: {selected_student.name} does NOT meet the requirements for **{selected_company.company_name} - {selected_company.job_title}**.")

        # Breakdown in tabular format
        st.subheader("Criteria-by-Criteria Diagnostics")

        criteria_rows = [
            {
                "Criteria": "Minimum CGPA",
                "Company Requirement": f"≥ {selected_company.min_cgpa:.2f}",
                "Student Value": f"{selected_student.cgpa:.2f}",
                "Status": "✅ Pass" if criteria["cgpa"]["met"] else "❌ Fail",
                "Explanation": criteria["cgpa"]["detail"]
            },
            {
                "Criteria": "Branch / Department",
                "Company Requirement": ", ".join(selected_company.eligible_branches),
                "Student Value": selected_student.branch,
                "Status": "✅ Pass" if criteria["branch"]["met"] else "❌ Fail",
                "Explanation": criteria["branch"]["detail"]
            },
            {
                "Criteria": "Active Backlogs",
                "Company Requirement": f"≤ {selected_company.max_backlogs}",
                "Student Value": str(selected_student.backlogs),
                "Status": "✅ Pass" if criteria["backlogs"]["met"] else "❌ Fail",
                "Explanation": criteria["backlogs"]["detail"]
            },
            {
                "Criteria": "Graduation Year",
                "Company Requirement": ", ".join(map(str, selected_company.eligible_graduation_years)),
                "Student Value": str(selected_student.graduation_year),
                "Status": "✅ Pass" if criteria["graduation_year"]["met"] else "❌ Fail",
                "Explanation": criteria["graduation_year"]["detail"]
            },
            {
                "Criteria": "Technical Skills",
                "Company Requirement": ", ".join(selected_company.required_skills),
                "Student Value": ", ".join(selected_student.skills),
                "Status": "✅ Pass" if criteria["skills"]["met"] else "❌ Fail",
                "Explanation": criteria["skills"]["detail"]
            }
        ]

        st.dataframe(pd.DataFrame(criteria_rows), use_container_width=True)

        if not is_eligible:
            st.markdown("##### Specific Reasons for Disqualification:")
            for idx, r in enumerate(reasons, 1):
                st.write(f"{idx}. {r}")

            if missing_skills:
                st.warning(f"💡 **Missing Technical Skills to acquire**: {', '.join(missing_skills)}")


# ==========================================
# 9. ELIGIBLE CANDIDATES FOR JOB
# ==========================================
elif menu == "📋 Eligible Candidates for Job":
    st.markdown('<div class="main-title">Eligible Candidates by Job Opening</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Filter and export candidates who qualify for a selected corporate recruitment drive.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    all_companies = company_mgr.get_all_companies()

    if not all_companies:
        st.warning("No companies configured yet.")
    elif not all_students:
        st.warning("No students registered yet.")
    else:
        c_options = {f"{c.company_name} - {c.job_title} ({c.company_id})": c for c in all_companies}
        selected_company_key = st.selectbox("Select Target Company Job:", list(c_options.keys()))
        target_company = c_options[selected_company_key]

        eligible, ineligible = find_eligible_students(all_students, target_company)

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Eligible Candidates", len(eligible))
        with col2:
            st.metric("Ineligible Candidates", len(ineligible))

        tabs = st.tabs(["✅ Eligible Candidates List", "❌ Ineligible Candidates Breakdown"])

        with tabs[0]:
            if eligible:
                st.success(f"{len(eligible)} candidate(s) meet all criteria!")
                eligible_studs = [Student.from_dict(item["student"]) for item in eligible]
                df_el = students_to_dataframe(eligible_studs)
                st.dataframe(df_el, use_container_width=True)
                csv_bytes = df_el.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="⬇️ Download Eligible Candidates (CSV)",
                    data=csv_bytes,
                    file_name=f"eligible_{target_company.company_id}.csv",
                    mime="text/csv",
                )
            else:
                st.warning("Zero students are currently eligible for this opening.")

        with tabs[1]:
            if ineligible:
                ineligible_rows = []
                for item in ineligible:
                    s_data = item["student"]
                    res = item["result"]
                    ineligible_rows.append({
                        "ID": s_data["student_id"],
                        "Name": s_data["name"],
                        "Branch": s_data["branch"],
                        "CGPA": f"{s_data['cgpa']:.2f}",
                        "Backlogs": s_data["backlogs"],
                        "Disqualification Reasons": " | ".join(res["reasons"]),
                        "Missing Skills": ", ".join(res["missing_skills"]) if res["missing_skills"] else "None"
                    })
                st.dataframe(pd.DataFrame(ineligible_rows), use_container_width=True)
            else:
                st.info("No students are ineligible.")


# ==========================================
# 10. FILTER & SORT STUDENTS
# ==========================================
elif menu == "🔎 Filter & Sort Students":
    st.markdown('<div class="main-title">Search, Filter & Sort Records</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Advanced querying using Python built-in lists, sorting, conditionals, and filtering.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()

    # Extract unique branches, skills, and years for dropdown filters
    all_branches = sorted(list(set(s.branch for s in all_students)))
    all_skills = set()
    for s in all_students:
        for sk in s.skills:
            all_skills.add(sk)
    all_skills = sorted(list(all_skills))

    with st.expander("Filter Criteria Options", expanded=True):
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            sel_branch = st.selectbox("Filter by Branch:", ["All"] + all_branches)
            search_name = st.text_input("Search Name / ID:", placeholder="Substring search...")
        with f_col2:
            min_cgpa_filter = st.slider("Minimum CGPA:", min_value=0.0, max_value=10.0, value=0.0, step=0.1)
            sel_skill = st.selectbox("Must possess skill:", ["All"] + all_skills)
        with f_col3:
            max_backlogs_filter = st.number_input("Max Backlogs Allowed:", min_value=0, max_value=10, value=5)
            grad_year_filter = st.selectbox("Graduation Year:", ["All", 2024, 2025, 2026, 2027, 2028])

    s_col1, s_col2 = st.columns(2)
    with s_col1:
        sort_by = st.selectbox("Sort records by:", [
            ("CGPA", "cgpa"),
            ("Name", "name"),
            ("Graduation Year", "graduation_year"),
            ("Student ID", "student_id"),
            ("Backlogs", "backlogs")
        ], format_func=lambda x: x[0])[1]
    with s_col2:
        sort_order = st.radio("Sort Order:", ["Descending", "Ascending"], horizontal=True)
        reverse = (sort_order == "Descending")

    # Apply Filtering
    gy = int(grad_year_filter) if grad_year_filter != "All" else None
    filtered = student_mgr.filter_students(
        branch=sel_branch,
        min_cgpa=min_cgpa_filter,
        skill=sel_skill,
        max_backlogs=max_backlogs_filter,
        graduation_year=gy
    )

    if search_name:
        filtered = [s for s in filtered if search_name.lower() in s.name.lower() or search_name.lower() in s.student_id.lower()]

    # Apply Sorting
    sorted_result = student_mgr.sort_students(filtered, sort_by=sort_by, reverse=reverse)

    st.write(f"Matched **{len(sorted_result)}** students:")
    if sorted_result:
        st.dataframe(students_to_dataframe(sorted_result), use_container_width=True)
    else:
        st.info("No students match the chosen filter combinations.")


# ==========================================
# 11. AI PLACEMENT ASSISTANT
# ==========================================
elif menu == "🤖 AI Placement Assistant":
    st.markdown('<div class="main-title">🤖 CareerCraft AI Placement Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Natural language AI advisor for eligibility verification, student statistics, and interview readiness.</div>', unsafe_allow_html=True)

    all_students = student_mgr.get_all_students()
    all_companies = company_mgr.get_all_companies()

    # Context Selector / Quick Action Bar
    top_col1, top_col2 = st.columns([2, 1])
    with top_col1:
        student_choices = ["None (General Query)"] + [f"{s.name} ({s.student_id})" for s in all_students]
        selected_stud_label = st.selectbox("Focus on a specific student (optional):", student_choices)
        focused_student_id = None
        if selected_stud_label != "None (General Query)":
            for s in all_students:
                if f"{s.name} ({s.student_id})" == selected_stud_label:
                    focused_student_id = s.student_id
                    break

    with top_col2:
        if st.button("🧹 Clear Chat History", use_container_width=True):
            st.session_state.chat_history = [
                {
                    "role": "assistant",
                    "content": "👋 Chat reset! Ask me anything about student eligibility or company openings."
                }
            ]
            st.rerun()

    # Quick Suggestion Prompts
    st.markdown("##### 💡 Suggested Quick Prompts:")
    suggested_cols = st.columns(4)
    quick_prompt = None

    first_st = all_students[0].name.split()[0] if all_students else "Student"
    first_co = all_companies[0].company_name if all_companies else "Company"

    with suggested_cols[0]:
        if st.button(f"🔍 Is {first_st} eligible for {first_co}?", use_container_width=True):
            quick_prompt = f"Is {first_st} eligible for {first_co}?"
    with suggested_cols[1]:
        if st.button("🏢 List all hiring companies", use_container_width=True):
            quick_prompt = "Which companies are currently hiring?"
    with suggested_cols[2]:
        if st.button("🏆 Who has highest CGPA?", use_container_width=True):
            quick_prompt = "Who has the highest CGPA?"
    with suggested_cols[3]:
        if st.button("🎯 Interview preparation tips", use_container_width=True):
            quick_prompt = "Give me interview preparation and resume tips."

    st.markdown("---")

    # Render Chat History
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                with st.chat_message("user", avatar="🎓"):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant", avatar="🤖"):
                    st.markdown(msg["content"])

    # Chat Input Box
    user_input = st.chat_input("Ask CareerCraft AI a question (e.g. 'Is Bharath eligible for TCS?')...")

    # Process prompt from either input bar or quick suggestion button
    active_query = user_input or quick_prompt

    if active_query:
        # Append User Message
        st.session_state.chat_history.append({"role": "user", "content": active_query})

        # Generate Contextual Response via AI Assistant
        response_text = ai_assistant.generate_response(
            active_query, selected_student_id=focused_student_id
        )

        # Append Assistant Response
        st.session_state.chat_history.append({"role": "assistant", "content": response_text})
        st.rerun()


# ==========================================
# 12. CLOSED CAMPUS / ALUMNI PILOT
# ==========================================
elif menu == "🤝 Closed Campus / Alumni Pilot":
    st.markdown('<div class="main-title">🤝 Closed Campus / Alumni Pilot</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Verified campus referrals, explainable bridge paths, and structured alumni mentorship.</div>', unsafe_allow_html=True)

    # Campus Email / Invite-Code Gate
    if not st.session_state.get("pilot_gate_verified", False):
        st.info("🔒 This pilot is restricted to verified campus emails or invite codes.")
        with st.form("pilot_gate_form"):
            gate_email = st.text_input("Campus Email", placeholder="e.g. student@college.edu")
            gate_code = st.text_input("Pilot Invite Code (optional if using campus email)", placeholder="e.g. CAMPUS-PILOT-2026")
            if st.form_submit_button("Verify Campus Access", use_container_width=True):
                ok, msg = verify_campus_gate(gate_email, gate_code)
                if ok:
                    st.session_state["pilot_gate_verified"] = True
                    st.session_state["pilot_gate_email"] = gate_email.strip().lower()
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
    else:
        pilot_tab_student, pilot_tab_alumni = st.tabs(["🎓 Student View (Bridge & Referrals)", "🏛️ Alumni View (Mentor Console)"])

        with pilot_tab_student:
            all_students = student_mgr.get_all_students()
            all_companies = company_mgr.get_all_companies()
            if not all_students or not all_companies:
                st.warning("Please ensure both students and companies are registered.")
            else:
                s_map = {f"{s.name} ({s.student_id})": s for s in all_students}
                c_map = {f"{c.company_name} - {c.job_title} ({c.company_id})": c for c in all_companies}
                col_a, col_b = st.columns(2)
                with col_a:
                    sel_s = s_map[st.selectbox("Select Student:", list(s_map.keys()), key="pilot_stud")]
                with col_b:
                    sel_c = c_map[st.selectbox("Select Target Company:", list(c_map.keys()), key="pilot_comp")]

                elig = check_eligibility(sel_s, sel_c)
                if elig["is_eligible"]:
                    st.success(f"✅ Eligible! Met criteria: {', '.join(elig['met'])}")
                else:
                    st.warning(f"⚠️ Gaps in: {', '.join(elig['missing'])}")
                    bridge = elig.get("closest_bridge")
                    if bridge:
                        st.info(
                            f"🌉 **Closest Bridge Path ({bridge['gap_key']}):** {bridge['title']} "
                            f"(~{bridge['estimated_hours']}h) | Cohort Opt-Ins: **{bridge['cohort_opt_in_count']}**"
                        )
                        if st.button("✋ Opt-in to this Bridge Cohort"):
                            if alumni_mgr.opt_in_bridge_task(bridge["gap_key"]):
                                st.success("Opted in! Cohort count updated.")
                                st.rerun()

                st.markdown("---")
                st.subheader("📨 Draft & Send Structured Alumni Request")
                avail_alumni = alumni_mgr.get_available_alumni(company_id=sel_c.company_id, mask_contact=True)
                if not avail_alumni:
                    st.info("No active alumni mentors with remaining capacity for this company.")
                else:
                    alum_opts = {f"{a['user_id']} — {a['role_title']} ({a['verified_campus_email']})": a for a in avail_alumni}
                    sel_alum = alum_opts[st.selectbox("Choose Alumni Mentor:", list(alum_opts.keys()))]
                    ask_type = st.selectbox("Ask Type:", ["referral", "resume_review", "mock_interview"])
                    proof_link = st.text_input("Proof Link (GitHub / Portfolio URL):", placeholder="https://github.com/...")

                    draft_res = ai_assistant.draft_structured_request(sel_s.student_id, sel_c.company_id, ask_type, proof_link)
                    pitch_text = st.text_area("Structured 3-Part Pitch:", value=draft_res.get("pitch_text", ""), height=140)

                    c_send, c_flag = st.columns([3, 1])
                    with c_send:
                        if st.button("🚀 Send Request", use_container_width=True):
                            is_gen, gen_msg = ai_assistant.is_generic_pitch(pitch_text)
                            if is_gen:
                                st.error(f"❌ {gen_msg}")
                            else:
                                ok, msg, _ = alumni_mgr.create_referral_request(
                                    sel_s.student_id, sel_alum["id"], sel_c.company_id, sel_c.job_title, ask_type, pitch_text, proof_link
                                )
                                if ok:
                                    st.success(f"✅ {msg}")
                                    st.rerun()
                                else:
                                    st.error(f"❌ {msg}")
                    with c_flag:
                        if st.button("🚩 Flag Alumni", use_container_width=True):
                            alumni_mgr.flag_record("alumni_profile", str(sel_alum["id"]), sel_s.student_id, "User flagged from pilot UI")
                            st.toast("Flagged for pilot moderation.")

                st.markdown("##### Your Recent Requests")
                my_reqs = alumni_mgr.get_student_requests(sel_s.student_id)
                if my_reqs:
                    st.dataframe(pd.DataFrame(my_reqs)[["id", "company_id", "ask_type", "status", "alumni_email", "expires_at"]], use_container_width=True)

        with pilot_tab_alumni:
            st.subheader("🏛️ Alumni Mentor Console")
            with st.expander("➕ Opt-In / Update Alumni Profile", expanded=False):
                with st.form("alumni_optin_form"):
                    a_uid = st.text_input("Alumni User ID *", value="alum_01")
                    a_cid = st.text_input("Company ID *", value="C201")
                    a_role = st.text_input("Role Title *", value="Software Engineer")
                    a_year = st.number_input("Graduation Year *", 2000, 2026, 2022)
                    a_tags = st.text_input("Help Tags (comma-separated)", value="referral, resume_review")
                    a_email = st.text_input("Verified Campus Email *", value="alum@college.edu")
                    a_cap = st.number_input("Monthly Request Cap *", 1, 20, 3)
                    a_active = st.checkbox("Active (uncheck for Quiet Mode)", value=True)
                    if st.form_submit_button("Save Alumni Profile"):
                        ok, msg, _ = alumni_mgr.upsert_alumni_profile(
                            a_uid, a_cid, a_role, int(a_year), a_tags.split(","), a_email, int(a_cap), a_active
                        )
                        st.success(msg) if ok else st.error(msg)

            all_alum = alumni_mgr.get_available_alumni(mask_contact=False)
            if all_alum:
                alum_sel = st.selectbox("Select Alumni Account:", [f"{a['id']}: {a['user_id']} ({a['company_id']})" for a in all_alum])
                alum_id = int(alum_sel.split(":")[0])
                reqs = alumni_mgr.get_alumni_requests(alum_id)
                for r in reqs:
                    with st.expander(f"Request #{r['id']} from {r['student_id']} — Status: {r['status']}"):
                        st.write(r["pitch_text"])
                        if r["proof_link"]:
                            st.write(f"**Proof:** {r['proof_link']}")
                        b1, b2, b3 = st.columns(3)
                        with b1:
                            if r["status"] == "sent" and st.button("✅ Accept", key=f"acc_{r['id']}"):
                                alumni_mgr.update_request_status(r["id"], "accepted")
                                st.rerun()
                        with b2:
                            if r["status"] == "sent" and st.button("❌ Decline", key=f"dec_{r['id']}"):
                                alumni_mgr.update_request_status(r["id"], "declined")
                                st.rerun()
                        with b3:
                            stage = st.selectbox("Outcome Stage:", list(VALID_OUTCOME_STAGES), key=f"stg_{r['id']}")
                            if st.button("📝 Log Outcome", key=f"out_{r['id']}"):
                                alumni_mgr.log_outcome(r["id"], stage)
                                st.rerun()


# ==========================================
# 13. DATA MANAGEMENT & RELOAD
# ==========================================
elif menu == "💾 Data Management & Reload":
    st.markdown('<div class="main-title">Data Management & Persistence</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">View raw JSON data files, reload cache, or reset sample data.</div>', unsafe_allow_html=True)

    import json as _json
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔄 Force Reload from JSON Files", use_container_width=True):
            student_mgr.load_data()
            company_mgr.load_data()
            st.success("Successfully reloaded all records from JSON files on disk!")
            st.rerun()
    with col2:
        st.download_button(
            label="⬇️ Backup students.json",
            data=_json.dumps(student_mgr.get_all_as_dicts(), indent=4).encode("utf-8"),
            file_name="students_backup.json",
            mime="application/json",
            use_container_width=True,
        )
    with col3:
        st.download_button(
            label="⬇️ Backup companies.json",
            data=_json.dumps(company_mgr.get_all_as_dicts(), indent=4).encode("utf-8"),
            file_name="companies_backup.json",
            mime="application/json",
            use_container_width=True,
        )

    tabs = st.tabs(["📄 students.json", "📄 companies.json", "🛡️ Audit Log & Flags"])
    with tabs[0]:
        st.write(f"File Path: `{student_mgr.filepath}`")
        st.json(student_mgr.get_all_as_dicts())

    with tabs[1]:
        st.write(f"File Path: `{company_mgr.filepath}`")
        st.json(company_mgr.get_all_as_dicts())

    with tabs[2]:
        st.subheader("Admin Audit Log")
        audit_logs = get_admin_audit_logs(limit=50)
        if audit_logs:
            st.dataframe(pd.DataFrame(audit_logs), use_container_width=True)
        else:
            st.info("No admin company mutations logged yet.")
        st.subheader("Moderation Flags")
        flags = alumni_mgr.get_moderation_flags(limit=50)
        if flags:
            st.dataframe(pd.DataFrame(flags), use_container_width=True)
        else:
            st.info("No moderation flags submitted.")
