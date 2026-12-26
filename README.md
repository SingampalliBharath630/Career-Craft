# CareerCraft – Student Placement Readiness Portal

**CareerCraft** is a complete, beginner-friendly, and modular Student Placement Readiness system built in Python and Streamlit with an intelligent AI Placement Assistant. It manages student profiles, technical skillsets, and academic metrics, evaluates student eligibility against corporate recruitment benchmarks, and persists all records cleanly in JSON format without reliance on heavy databases or external paid services.

---

## 🌟 Key Features

1. **Placement Readiness Dashboard**:
   - Total students registered, total companies, and active corporate openings.
   - Dynamic real-time calculation of eligible candidates and qualification rates for chosen jobs.
   - Visual branch-wise and graduation-year student distributions.

2. **Student Profile Management**:
   - Register students with complete validation: Student ID, Name, Email format, Branch, CGPA (0.0–10.0), Backlogs, Skills, and Graduation Year.
   - Tabular directory view.
   - Substring search and edit capabilities.
   - Safe deletion with immediate persistence.

3. **Company & Criteria Management**:
   - Configure corporate job openings: Company ID, Name, Job Role, Minimum CGPA, Eligible Branches, Maximum Allowed Backlogs, Eligible Graduation Batches, and Mandatory Technical Skills.
   - View, update, or remove job criteria.

4. **Dynamic Placement Eligibility Engine**:
   - Zero hardcoded results: evaluates students against company requirements dynamically.
   - Multi-criteria diagnostics:
     - CGPA qualification
     - Department / Branch matching
     - Active backlog clearance
     - Graduation year batch matching
     - Case-insensitive normalized technical skill comparison (e.g. `java`, `Java`, `JAVA` treated uniformly)
   - Diagnostic breakdown explaining exact reasons for disqualification and missing mandatory skills.

5. **Advanced Search, Filter, and Sort**:
   - Filter by Department, Minimum CGPA, Skill possession, Maximum backlogs, and Graduation Year.
   - Sort by CGPA (descending/ascending), Name, Student ID, Backlogs, or Graduation Year.

6. **🤖 AI Placement Assistant**:
   - Natural language eligibility questions (*"Is Rahul eligible for TechNova?"*).
   - In-depth student skill roadmaps (Python, Java, SQL, AWS).
   - Instant campus interview preparation tips and resume optimization guidelines.

7. **Robust File Handling & Persistent Storage**:
   - All records stored in `data/students.json` and `data/companies.json`.
   - Data persists across server reboots.
   - Safe fallbacks for missing or corrupt files.

---

## 📁 Project Folder Structure

```
careercraft/
├── app.py                  # Main Streamlit Web Application
├── student.py              # Student class model and validation
├── company.py              # Company class model and validation
├── eligibility.py          # Dynamic eligibility evaluation engine
├── student_manager.py      # Student CRUD, filter, and sorting operations
├── company_manager.py      # Company CRUD operations
├── ai_assistant.py         # AI Placement Assistant engine
├── file_handler.py         # Safe JSON read/write persistence
├── verify_backend.py       # Automated unit tests for core logic
├── requirements.txt        # Python dependency manifest
├── README.md               # Documentation and execution instructions
└── data/
    ├── students.json       # JSON file containing persistent student records
    └── companies.json      # JSON file containing persistent company records
```

---

## 🚀 Execution Instructions (Windows PowerShell in VS Code)

### Step 1: Open Terminal in Project Directory
In Visual Studio Code, open the folder `c:\careercraft` and launch PowerShell.

### Step 2: Install Dependencies
```powershell
python -m pip install -r requirements.txt
```

### Step 3: Run Backend Unit Tests
To verify all core logic, sample eligibility tests, and AI assistant:
```powershell
python verify_backend.py
```

### Step 4: Launch the Streamlit Web Application
```powershell
streamlit run app.py
```
Streamlit will automatically open your browser at `http://localhost:8501`.
