import os
import streamlit as st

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
APP_DESCRIPTION = (
    "Personalized learning roadmaps, skill-gap analysis, practical "
    "project ideas and interview guidance for students."
)

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🎯",
    layout="wide"
)

# =====================================
# GROQ API CONFIGURATION
# =====================================

try:
    os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except Exception:
    pass

# =====================================
# DESIGN
# =====================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#0B1220,#101D30);
    color: #F1F5F9;
}
.block-container {
    padding-top: 2rem;
    max-width: 1200px;
}
.hero {
    background: linear-gradient(120deg,#123B48,#172B45);
    padding: 28px;
    border-radius: 18px;
    border: 1px solid #286B75;
    margin-bottom: 20px;
}
.hero h1 {
    color: #5EEAD4;
    font-size: 38px;
}
.hero p {
    color: #CBD5E1;
    font-size: 16px;
}
div[data-testid="stMetric"] {
    background: #192A40;
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #29445B;
}
div.stButton > button {
    background: #0D9488;
    color: white;
    border-radius: 10px;
    border: none;
    padding: 10px 18px;
    font-weight: bold;
}
div.stButton > button:hover {
    background: #0F766E;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# =====================================
# SESSION STATE
# =====================================

defaults = {
    "profile": None,
    "result": None,
    "quiz_review": None,
    "interview_review": None
}

for key, value in defaults.items():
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

with st.sidebar:

    st.title("🎯 " + APP_NAME)

    st.caption("Pakistan Career Intelligence")

    st.divider()

    st.subheader("Platform Modules")

    st.write("🔍 Skill Gap Analyzer")
    st.write("🗺️ Career Planner")
    st.write("📚 Learning Roadmap")
    st.write("💡 Project Ideas")
    st.write("📺 Video Learning Links")
    st.write("🇵🇰 Pakistan JobMate")
    st.write("🎓 Research and Fellowships")
    st.write("📝 Job and Apply Links")
    st.write("🧠 AI Quiz")
    st.write("🎤 Mock Interview")

    st.divider()

    st.caption("Powered by Groq + Streamlit")

# =====================================
# DASHBOARD
# =====================================

st.header("Your Career Dashboard")

col1, col2, col3 = st.columns(3)

col1.metric("AI Workflow", "6 Stages")
col2.metric("Fields", "All Fields")
col3.metric("Career Paths", "Jobs + Research")

st.divider()

# =====================================
# USER PROFILE
# =====================================

st.header("👤 Build Your Career Profile")

st.caption(
    "Works for every field: IT, engineering, medical, police, army, "
    "teaching, business, law, science and more."
)

with st.form("profile_form"):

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

    if (
        not name.strip()
        or not skills.strip()
        or not career_goal.strip()
    ):

        st.error(
            "Please enter your name, career goal and current skills."
        )

    else:

        try:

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

if result:

    st.divider()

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

st.markdown(
    f"""
    <center>
    🎯 {APP_NAME} | Python + Streamlit + Groq AI
    <br>
    Pakistan Career Intelligence Platform 🇵🇰
    </center>
    """,
    unsafe_allow_html=True
)

