import os
import json
import html
from dataclasses import asdict

import streamlit as st

from ai_core import UserProfile
from workflow import run_full_workflow, evaluate_quiz, evaluate_interview, generate_adaptive_roadmap
from links import show_links
import database as db
from workflow import (
    UserProfile,
    RESEARCH_SECTOR,
    ROADMAP_STAGE,
    research_goal,
    run_full_workflow,
    evaluate_quiz,
    evaluate_interview
)
from links import show_links
from roadmap_report import show_roadmap_report

APP_NAME = "CareerPilot"
APP_DESCRIPTION = "Measure your career readiness. Close skill gaps. Build a practical path to employment."

st.set_page_config(page_title=APP_NAME, page_icon="🎯", layout="wide", initial_sidebar_state="expanded")

# Read secrets without silently hiding configuration errors.
if not os.getenv("GROQ_API_KEY"):
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        if key:
            os.environ["GROQ_API_KEY"] = key
    except Exception:
        pass

db.init_db()

st.markdown("""
<style>
.stApp {background:linear-gradient(135deg,#091321 0%,#102238 55%,#0b1b2c 100%); color:#edf4fb;}
.block-container {max-width:1320px;padding-top:1.5rem;padding-bottom:3rem;}
[data-testid="stMetric"] {background:#142b40;border:1px solid #28506a;padding:15px;border-radius:14px;}
.hero {padding:28px 30px;border:1px solid #286579;border-radius:20px;background:linear-gradient(115deg,#123b49,#172b45);margin-bottom:18px;}
.hero h1 {color:#5eead4;font-size:2.35rem;margin-bottom:4px;}
.hero p {color:#d4e3ef;margin-bottom:0.3rem;}
section[data-testid="stSidebar"] {background:#0a1726;}
.stButton>button,.stFormSubmitButton>button {border-radius:10px;border:0;background:#0d9488;color:white;font-weight:650;}
.stButton>button:hover,.stFormSubmitButton>button:hover {background:#0f766e;color:white;}
.small-note {color:#a9bfd0;font-size:.88rem;}
</style>
""", unsafe_allow_html=True)

DEFAULTS = {
    "user": None, "profile": None, "result": None, "quiz_review": None,
    "interview_review": None, "auth_mode": "Sign in"
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =====================================
# HEADER
# =====================================

st.markdown(f"""
<div class="hero">
    <h1>🎯 {APP_NAME}</h1>
    <p>{APP_DESCRIPTION}</p>
    <p>Discover Skills • Build Careers • Prepare for Jobs and Research</p>
</div>
""", unsafe_allow_html=True)

# =====================================
# SIDEBAR
# =====================================

def profile_from_dict(data):
    allowed = set(UserProfile.__dataclass_fields__)
    return UserProfile(**{k: v for k, v in data.items() if k in allowed})


def restore_user_data():
    user = st.session_state.user
    if not user:
        return
    saved = db.load_profile(user["id"])
    if saved:
        st.session_state.profile = profile_from_dict(saved)
    previous_run = db.load_latest_workflow(user["id"])
    if previous_run:
        st.session_state.result = previous_run


def auth_screen():
    st.markdown(f'<div class="hero"><h1>🎯 {APP_NAME}</h1><p>{APP_DESCRIPTION}</p><p>Pakistan Career Intelligence · AI-powered skill development</p></div>', unsafe_allow_html=True)
    st.subheader("Welcome to your career workspace")
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown("### A measurable career-development system")
        st.write("- Competency scorecard with current and required proficiency levels")
        st.write("- Adaptive learning plan based on priority gaps and assessment results")
        st.write("- Pakistan-focused public- and private-sector career guidance")
        st.write("- AI-generated MCQ assessment and structured mock-interview feedback")
        st.info("Create an account to save your profile, career plans and assessment history in the local SQLite database.")
    with right:
        mode = st.radio("Account", ["Sign in", "Create account"], horizontal=True, key="auth_mode_radio")
        with st.form("auth_form", clear_on_submit=False):
            if mode == "Create account":
                display_name = st.text_input("Full name")
            else:
                display_name = ""
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password", help="At least 10 characters for new accounts.")
            submitted = st.form_submit_button("Continue", use_container_width=True)
        if submitted:
            try:
                if mode == "Create account":
                    user = db.create_user(email, display_name, password)
                else:
                    user = db.authenticate(email, password)
                    if not user:
                        raise ValueError("Email or password is incorrect.")
                st.session_state.user = user
                restore_user_data()
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    st.caption("Security note: passwords are stored as salted PBKDF2-SHA256 hashes, never as plain text. This is a local SQLite account system, not enterprise identity management.")


if not st.session_state.user:
    auth_screen()
    st.stop()

user = st.session_state.user
with st.sidebar:
    st.markdown("## 🎯 CareerPilot")
    st.caption("Pakistan Career Intelligence")
    st.write(f"Signed in as **{user['display_name']}**")
    st.divider()
    st.markdown("**Workspace**")
    st.write("📊 Career dashboard")
    st.write("🧭 Competency scorecard")
    st.write("🗺️ Adaptive roadmap")
    st.write("🇵🇰 Pakistan JobMate")
    st.write("🧠 AI assessment")
    st.write("🎤 Mock interview")
    st.write("🎓 Research and Fellowships")
    st.write("📝 Job and Apply Links")
    st.write("🧠 AI Quiz")
    st.write("🎤 Mock Interview")

    st.divider()
    if st.button("Sign out", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

st.markdown(f'<div class="hero"><h1>🎯 {APP_NAME}</h1><p>{APP_DESCRIPTION}</p><p>Welcome back, {html.escape(user["display_name"])}. Your progress is saved to your account.</p></div>', unsafe_allow_html=True)

stats = db.dashboard_stats(user["id"])
profile = st.session_state.profile
result = st.session_state.result
readiness = None
if result and result.get("skill_gap_data"):
    readiness = result["skill_gap_data"].get("readiness_score")

st.header("Career dashboard")
metric_cols = st.columns(4)
metric_cols[0].metric("Career readiness", f"{readiness}%" if readiness is not None else "Not assessed", help="Weighted estimate based on self-ratings and AI-defined role requirements.")
metric_cols[1].metric("Plans generated", stats["runs"])
metric_cols[2].metric("Assessments saved", stats["assessments"])
metric_cols[3].metric("Workflow stages", f"{len(result['completed'])}/6" if result else "0/6")
if readiness is not None:
    st.progress(readiness / 100)
    st.caption("Readiness is an initial estimate, not a validated prediction of hiring success. It improves when you update skill levels using evidence.")

with st.expander("Recent assessment history", expanded=False):
    if stats["recent"]:
        for item in stats["recent"]:
            score_text = f" · {item['score']}/{item['total']}" if item["score"] is not None and item["total"] is not None else ""
            st.write(f"**{item['assessment_type']}**{score_text} · {item['created_at']}")
    else:
        st.caption("Your quiz and interview history will appear here after your first assessment.")
# =====================================
# DASHBOARD
# =====================================

st.header("Your Career Dashboard")

col1, col2, col3 = st.columns(3)

col1.metric("AI Workflow", "6 Stages")
col2.metric("Fields", "All Fields")
col3.metric("Career Paths", "Jobs + Research")

st.divider()
st.header("Build or update your career profile")
st.caption("For self-ratings, use one entry per skill in the format Skill=Level, where 1 means beginner and 5 means independently proficient. Example: Python=3, Communication=4.")

saved = asdict(profile) if profile else {}
with st.form("profile_form"):
    name = st.text_input("Full name", value=saved.get("name", user["display_name"]))
    c1, c2 = st.columns(2)
    with c1:
        education_level = st.selectbox("Education level", ["Matric", "Intermediate", "Diploma", "Bachelor's", "Master's", "MPhil / PhD", "Other"], index=(["Matric", "Intermediate", "Diploma", "Bachelor's", "Master's", "MPhil / PhD", "Other"].index(saved.get("education", "").split(" in ")[0]) if saved.get("education", "").split(" in ")[0] in ["Matric", "Intermediate", "Diploma", "Bachelor's", "Master's", "MPhil / PhD", "Other"] else 3))
        field_of_study = st.text_input("Field of study", value=(saved.get("education", "").split(" in ", 1)[1] if " in " in saved.get("education", "") else ""), placeholder="Computer Science, Civil Engineering, MBBS, BBA, Law...")
        experience = st.selectbox("Experience level", ["Beginner", "Student / Fresher", "Intermediate", "Experienced"], index=( ["Beginner", "Student / Fresher", "Intermediate", "Experienced"].index(saved.get("experience", "Beginner")) if saved.get("experience", "Beginner") in ["Beginner", "Student / Fresher", "Intermediate", "Experienced"] else 0))
        provinces = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad", "AJK", "Gilgit-Baltistan"]
        province = st.selectbox("Province / region", provinces, index=provinces.index(saved.get("province", "Punjab")) if saved.get("province", "Punjab") in provinces else 0)
    with c2:
        career_goal = st.text_input("Career goal / target job", value=saved.get("career_goal", ""), placeholder="AI Engineer, CSS Officer, Civil Engineer, Doctor...")
        sectors = ["Private Sector", "Government Sector", "Both Private and Government"]
        target_sector = st.selectbox("Preferred job sector", sectors, index=sectors.index(saved.get("target_sector", sectors[2])) if saved.get("target_sector", sectors[2]) in sectors else 2)
        exams = ["Not Applicable", "FPSC / CSS", "PMS (Provincial Management Service)", "PPSC", "SPSC", "KPPSC", "BPSC", "NTS", "Police Recruitment (Constable / ASI / SI)", "Army / Navy / PAF Commission (ISSB)", "Teaching Jobs (PST / EST / SST / Lecturer)", "Banking Jobs", "Other"]
        saved_exam = saved.get("government_exam", "Not Applicable")
        government_exam = st.selectbox("Government job / exam target", exams, index=exams.index(saved_exam) if saved_exam in exams else 0)
    custom_exam = st.text_input("Other exam / test (optional)", value=(saved_exam if saved_exam not in exams else ""))
    skills = st.text_area("Current skills (comma-separated)", value=saved.get("skills", ""), placeholder="Python, AutoCAD, accounting, first aid, public speaking...")
    skill_levels = st.text_area("Current proficiency ratings (1-5)", value=saved.get("skill_levels", ""), placeholder="Python=3, AutoCAD=2, Communication=4")
    weak_areas = st.text_area("Weak areas (comma-separated)", value=saved.get("weak_areas", ""), placeholder="English, mathematics, programming, interview confidence...")
    c1, c2, c3 = st.columns(3)
    with c1:
        study_hours = st.slider("Daily study hours", 1, 12, int(saved.get("study_hours", 3)))
    with c2:
        days = st.slider("Preparation days", 7, 180, int(saved.get("days", 30)))
    with c3:
        language_options = ["English", "Urdu"]
        language = st.selectbox("AI response language", language_options, index=language_options.index(saved.get("language", "English")) if saved.get("language", "English") in language_options else 0)
    submitted = st.form_submit_button("Save profile and generate AI career plan", use_container_width=True)

    name = st.text_input("Full Name")

    col1, col2 = st.columns(2)

    with col1:

        education_level = st.selectbox(
            "Education Level",
            [
                "Matric",
                "Intermediate",
                "Diploma",
                "Bachelor's",
                "Master's",
                "MPhil / PhD",
                "Other"
            ]
        )

        field_of_study = st.text_input(
            "Field of Study",
            placeholder=(
                "e.g. Computer Science, Civil Engineering, "
                "MBBS, BBA, Law, Physics"
            )
        )

        experience = st.selectbox(
            "Experience Level",
            [
                "Beginner",
                "Student / Fresher",
                "Intermediate",
                "Experienced"
            ]
        )

        province = st.selectbox(
            "Province / Region",
            [
                "Punjab",
                "Sindh",
                "Khyber Pakhtunkhwa",
                "Balochistan",
                "Islamabad",
                "AJK",
                "Gilgit-Baltistan"
            ]
        )

    with col2:

        career_goal = st.text_input(
            "Career Goal / Target Opportunity",
            max_chars=240,
            placeholder=(
                "e.g. AI Engineer, ASI Police, Civil Engineer, "
                "CSS Officer, Research Internship, PhD Fellowship"
            )
        )

        target_sector = st.selectbox(
            "Preferred Sector",
            [
                "Private Sector",
                "Government Sector",
                "Both Private and Government",
                RESEARCH_SECTOR
            ]
        )

        government_exam = st.selectbox(
            "Government Job / Exam Target",
            [
                "Not Applicable",
                "FPSC / CSS",
                "PMS (Provincial Management Service)",
                "PPSC",
                "SPSC",
                "KPPSC",
                "BPSC",
                "NTS",
                "Police Recruitment (Constable / ASI / SI)",
                "Army / Navy / PAF Commission (ISSB)",
                "Teaching Jobs (PST / EST / SST / Lecturer)",
                "Banking Jobs",
                "Other"
            ]
        )

        custom_exam = st.text_input(
            "Other Exam / Test (optional)",
            placeholder="Write here if your exam is not in the list"
        )

    skills = st.text_area(
        "Your Current Skills (separate with commas)",
        placeholder=(
            "e.g. Python, AutoCAD, first aid, accounting, "
            "MS Office, public speaking"
        )
    )

    weak_areas = st.text_area(
        "Your Weak Areas (separate with commas)",
        placeholder=(
            "e.g. English, Mathematics, General Knowledge, "
            "Programming, Interview confidence"
        )
    )

    col1, col2 = st.columns(2)

    with col1:

        study_hours = st.slider(
            "Daily Study Hours",
            1, 12, 3
        )

    with col2:

        days = st.slider(
            "Available Preparation Days",
            7, 180, 30
        )

    language = st.selectbox(
        "AI Response Language",
        ["English", "Urdu"]
    )

    submitted = st.form_submit_button(
        "🚀 Generate My AI Career Plan",
        use_container_width=True
    )

# =====================================
# RUN AI WORKFLOW
# =====================================

if submitted:
    if not name.strip() or not skills.strip() or not career_goal.strip():
        st.error("Please provide your name, career goal and current skills.")
    else:
        education = f"{education_level} in {field_of_study.strip()}" if field_of_study.strip() else education_level
        final_exam = custom_exam.strip() if custom_exam.strip() else government_exam
        profile = UserProfile(name=name.strip(), education=education, experience=experience, province=province, career_goal=career_goal.strip(), target_sector=target_sector, government_exam=final_exam, skills=skills.strip(), weak_areas=weak_areas.strip(), study_hours=study_hours, days=days, language=language, skill_levels=skill_levels.strip())
        st.session_state.profile = profile
        st.session_state.result = None
        st.session_state.quiz_review = None
        st.session_state.interview_review = None
        db.save_profile(user["id"], asdict(profile))
        progress = st.progress(0)
        status = st.empty()
        def update_progress(current, total, stage):
            progress.progress(current / total)
            status.info(f"Stage {current}/{total}: {stage}")
        try:
            with st.spinner("Generating your six-stage career plan..."):
                generated = run_full_workflow(profile, update_progress)
            st.session_state.result = generated
            db.save_workflow(user["id"], generated)
            if generated["success"]:
                progress.progress(1.0)
                status.success("Your career plan is ready and saved to your account.")

            if field_of_study.strip():
                education = (
                    f"{education_level} in {field_of_study.strip()}"
                )
            else:
                education = education_level

            if research_goal(career_goal, target_sector):
                target_sector = RESEARCH_SECTOR
                final_exam = "Not Applicable"
            elif custom_exam.strip():
                final_exam = custom_exam.strip()
            else:
                final_exam = government_exam

            profile = UserProfile(
                name=name.strip(),
                education=education,
                experience=experience,
                province=province,
                career_goal=career_goal.strip(),
                target_sector=target_sector,
                government_exam=final_exam,
                skills=skills,
                weak_areas=weak_areas,
                study_hours=study_hours,
                days=days,
                language=language
            )

            st.session_state.profile = profile
            st.session_state.result = None
            st.session_state.quiz_review = None
            st.session_state.interview_review = None

            progress = st.progress(0)

            status = st.empty()

            def update_progress(current, total, stage):

                progress.progress(current / total)

                status.info(
                    f"Stage {current}/{total}: {stage}"
                )

            with st.spinner(
                "Your AI career workflow is running..."
            ):

                result = run_full_workflow(
                    profile,
                    update_progress
                )

            st.session_state.result = result

            if result["success"]:

                progress.progress(100)

                status.success(
                    "All AI workflow stages completed!"
                )

            else:
                status.error(f"Workflow stopped at {generated['failed_stage']}")
                st.warning(generated["error"])
        except Exception as exc:
            st.error(f"Career workflow error: {exc}")

profile = st.session_state.profile
                status.error(
                    f"Failed at: {result['failed_stage']}"
                )

        except Exception:

            st.error(
                "Unable to generate your plan. Please retry."
            )

# =====================================
# DISPLAY AI RESULTS
# =====================================

result = st.session_state.result
if profile:
    st.divider()
    st.header("Your career workspace")
    tabs = st.tabs(["Skill scorecard", "Career plan", "Learning roadmap", "Pakistan JobMate", "Assessment", "Interview", "Resources & jobs"])
    if result and result.get("skill_gap_data"):
        metrics = result["skill_gap_data"]
        with tabs[0]:
            st.subheader("Competency scorecard")
            a, b = st.columns(2)
            a.metric("Estimated readiness", f"{metrics['readiness_score']}%")
            b.metric("Open competency gaps", metrics["open_gaps"])
            st.progress(metrics["readiness_score"] / 100)
            st.caption("Current levels are based on your self-ratings or a conservative baseline. Required levels are AI-estimated for your target role.")
            st.dataframe([{"Competency": x["skill"], "Current / 5": x["current_level"], "Required / 5": x["required_level"], "Gap": x["gap"], "Priority": x["priority"], "Action": x.get("learning_action", "")} for x in metrics["competencies"]], use_container_width=True, hide_index=True)
            st.download_button("Download competency scorecard (JSON)", json.dumps(metrics, ensure_ascii=False, indent=2), file_name="careerpilot_skill_scorecard.json", mime="application/json")
        with tabs[1]:
            output = result["completed"].get("1. Planning")
            st.markdown(output or "Generate a career plan to see your planning report.")
        with tabs[2]:
            output = result["completed"].get("3. Learning Roadmap")
            st.markdown(output or "Generate a career plan to see your adaptive roadmap.")
        with tabs[3]:
            output = result["completed"].get("4. Pakistan JobMate")
            st.markdown(output or "Generate a career plan to see Pakistan-specific career guidance.")
        with tabs[4]:
            if result.get("success") and result.get("quiz_data"):
                quiz_data = result["quiz_data"]
                with st.form("quiz_form"):
                    answers = {}
                    for i, question in enumerate(quiz_data["questions"]):
                        st.markdown(f"**Q{i+1}. {question['question']}**")
                        options = question["options"]
                        choice = st.radio("Choose one answer", ["— Not answered —", "A", "B", "C", "D"], format_func=lambda key, opts=options: key if key == "— Not answered —" else f"{key}. {opts[key]}", key=f"quiz_answer_{i}")
                        answers[str(i)] = None if choice == "— Not answered —" else choice
                    quiz_submit = st.form_submit_button("Evaluate assessment", use_container_width=True)
                if quiz_submit:
                    try:
                        review = evaluate_quiz(profile, quiz_data, answers)
                        st.session_state.quiz_review = review
                        db.save_assessment(user["id"], "Quiz", review["report"], review["score"], review["total"])
                    except Exception as exc:
                        st.error(f"Quiz evaluation error: {exc}")
                if st.session_state.quiz_review:
                    review = st.session_state.quiz_review
                    x, y, z = st.columns(3)
                    x.metric("Score", f"{review['score']}/{review['total']}")
                    y.metric("Percentage", f"{review['percent']}%")
                    z.metric("Unanswered", review["unanswered"])
                    st.markdown(review["report"])
                    if st.button("Refresh my roadmap using this assessment", key="refresh_roadmap"):
                        try:
                            with st.spinner("Adapting your roadmap to the assessment results..."):
                                updated = generate_adaptive_roadmap(profile, result.get("skill_gap_data", {}), review["report"])
                            st.session_state.result["completed"]["3. Learning Roadmap"] = updated
                            db.save_workflow(user["id"], st.session_state.result)
                            st.success("Your learning roadmap has been updated and saved.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not refresh the roadmap: {exc}")
            else:
                st.info("The assessment becomes available after all six workflow stages complete.")
        with tabs[5]:
            st.write("Practise a role-specific interview. The text-based evaluation does not infer vocal tone or body language.")
            with st.form("interview_form"):
                question = st.text_area("Interview question", placeholder="Tell me about yourself.")
                answer = st.text_area("Your answer", placeholder="Write your answer here...")
                interview_submit = st.form_submit_button("Evaluate my interview", use_container_width=True)
            if interview_submit:
                if not question.strip() or not answer.strip():
                    st.warning("Enter both the question and your answer.")
                else:
                    try:
                        with st.spinner("The AI interviewer is evaluating your response..."):
                            report = evaluate_interview(profile, question, answer)
                        st.session_state.interview_review = report
                        db.save_assessment(user["id"], "Mock interview", report)
                    except Exception as exc:
                        st.error(f"Interview evaluation error: {exc}")
            if st.session_state.interview_review:
                st.markdown(st.session_state.interview_review)
        with tabs[6]:
            show_links(profile)
    elif result:
        st.warning(f"The workflow did not finish. Completed {len(result['completed'])}/6 stages; failed at {result['failed_stage']}. You can correct the profile and generate again.")
        for stage, output in result["completed"].items():
            with st.expander(stage):
                st.markdown(output)
        st.error(result["error"])
    else:
        st.info("Your profile is saved. Generate your first AI career plan to populate your scorecard, roadmap, JobMate and assessments.")

    st.header("📊 Your Personalized AI Reports")

    completed = result["completed"]

    st.metric(
        "Completed Workflow Stages",
        f"{len(completed)}/6"
    )

    if completed:

        tabs = st.tabs(list(completed.keys()))

        for tab, (stage, output) in zip(
            tabs, completed.items()
        ):

            with tab:

                st.subheader(stage)

                if stage != ROADMAP_STAGE or not show_roadmap_report(
                    result, st.session_state.profile
                ):
                    st.markdown(output)

                st.download_button(
                    "⬇️ Download Markdown",
                    data=output,
                    file_name=stage.replace(" ", "_") + ".md",
                    mime="text/markdown",
                    key="download_" + stage
                )

    if not result["success"]:

        st.error(
            f"Workflow stopped at {result['failed_stage']}"
        )

        st.warning(result["error"])

# =====================================
# LEARNING, PROJECT, JOB AND APPLY LINKS
# =====================================

if result and result["success"] and st.session_state.profile:

    st.divider()

    st.header("🔗 Your Learning, Project, Job and Apply Links")

    show_links(st.session_state.profile)

# =====================================
# QUIZ ASSESSMENT
# =====================================

if result and result["success"]:

    st.divider()

    st.header("🧠 AI Skill Assessment Quiz")

    quiz_data = result["quiz_data"]

    with st.form("quiz_form"):

        answers = {}

        for i, question in enumerate(
            quiz_data["questions"]
        ):

            st.markdown(
                f"**Q{i+1}. {question['question']}**"
            )

            options = question["options"]

            answers[str(i)] = st.radio(
                "Select your answer",
                options=list(options.keys()),
                format_func=lambda x, options=options: (
                    f"{x}. {options[x]}"
                ),
                key=f"quiz_{i}"
            )

        quiz_submit = st.form_submit_button(
            "Evaluate My Quiz"
        )

    if quiz_submit:

        try:

            review = evaluate_quiz(
                st.session_state.profile,
                quiz_data,
                answers
            )

            st.session_state.quiz_review = review

        except Exception:

            st.error(
                "Unable to evaluate your quiz. Please retry."
            )

    if st.session_state.quiz_review:

        st.subheader("📈 Quiz Performance")

        st.markdown(
            st.session_state.quiz_review
        )

# =====================================
# MOCK INTERVIEW
# =====================================

if result and result["success"]:

    st.divider()

    st.header("🎤 AI Mock Interview")

    st.write(
        "Practice your interview answers and receive "
        "personalized feedback."
    )

    question = st.text_area(
        "Interview Question",
        placeholder="Tell me about yourself."
    )

    answer = st.text_area(
        "Your Answer",
        placeholder="Write your answer here..."
    )

    if st.button("Evaluate My Interview"):

        if not question.strip() or not answer.strip():

            st.warning(
                "Enter both question and answer."
            )

        else:

            try:

                with st.spinner(
                    "AI interviewer is evaluating..."
                ):

                    review = evaluate_interview(
                        st.session_state.profile,
                        question,
                        answer
                    )

                st.session_state.interview_review = review

            except Exception:

                st.error(
                    "Unable to evaluate your interview. Please retry."
                )

    if st.session_state.interview_review:

        st.subheader("🎯 Interview Performance Report")

        st.markdown(
            st.session_state.interview_review
        )

# =====================================
# FOOTER
# =====================================

st.divider()
st.caption("CareerPilot · Streamlit + Groq AI + SQLite · Always verify recruitment eligibility, vacancies and deadlines from official notices before applying.")
