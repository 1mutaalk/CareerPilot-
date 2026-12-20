import json

from ai_core import (
    UserProfile,
    call_ai,
    profile_text,
    language_rule,
    field_rule,
    previous_context,
)


# =====================================
# WORKFLOW STAGES
# =====================================

def stage_planning(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

STAGE: PLANNING
Understand the student's goal and create a clear preparation strategy.
Include:
1. Goal summary and what this job or exam needs in Pakistan
2. Success criteria
3. Main focus areas (put the weak subjects first)
4. A high-level timeline for {profile.days} days
{language_rule(profile)} Use markdown.
"""
    return call_ai(prompt)


def stage_skill_gap(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

Previous work:
{previous_context(context)}

STAGE: SKILL GAP ANALYSIS
1. List the skills and subjects required for "{profile.career_goal}"
   (technical skills, written test subjects, physical or professional
   requirements, soft skills).
2. Compare them with the student's current skills.
3. Show a markdown table: Skill / Subject | Status (Have, Partial,
   Missing) | Priority (High, Medium, Low).
4. Explain how to fix each weak area: "{profile.weak_areas}".
{language_rule(profile)}
"""
    return call_ai(prompt)


def stage_roadmap(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

Previous work:
{previous_context(context)}

STAGE: LEARNING ROADMAP
Create a realistic roadmap for {profile.days} days with
{profile.study_hours} study hours per day.
- Break it into weeks with daily or weekly topics.
- Give the weak areas ("{profile.weak_areas}") the most time.
- Add practice tasks, past-paper or mock-test practice (where the job
  has a test), revision days and a final week plan.
- Add 3 practical project ideas for the student's field (beginner,
  intermediate, advanced). For each: what to build, which skills it
  proves, and how to show it in a CV or interview.
- Suggest the TYPE of free learning source for each topic (for example
  YouTube lectures, free courses, official past papers). Do not write
  links.
{language_rule(profile)}
"""
    return call_ai(prompt)


def stage_jobmate(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

Previous work:
{previous_context(context)}

STAGE: PAKISTAN JOBMATE
Give job guidance for Pakistan for the sector "{profile.target_sector}"
and the target "{profile.career_goal}".
Include:
1. Suitable job titles and related careers
2. Typical eligibility (education, age, domicile or quota where
   relevant) with a note to verify the latest rules
3. Selection stages (written test, physical or medical test, interview,
   documents) and the main test subjects for "{profile.government_exam}"
   if a government exam is selected
4. Private sector tips if the sector includes private jobs
5. CV and interview tips for this field
6. Mistakes to avoid and how to apply correctly
Tell the student to verify all details on the official recruitment
website.
{language_rule(profile)}
"""
    return call_ai(prompt)


def parse_quiz(text):
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Quiz was not returned in JSON format.")

    data = json.loads(text[start:end + 1])
    questions = data.get("questions", [])
    clean = []

    for q in questions:
        options = q.get("options", {})
        if isinstance(options, list):
            options = {chr(65 + i): o for i, o in enumerate(options)}
        options = {
            str(k).strip().upper(): str(v) for k, v in options.items()
        }
        answer = str(q.get("answer", "")).strip().upper()[:1]

        if q.get("question") and len(options) >= 2 and answer in options:
            clean.append({
                "question": str(q["question"]),
                "options": options,
                "answer": answer,
                "explanation": str(q.get("explanation", "")),
            })

    if not clean:
        raise ValueError("No valid quiz questions were generated.")

    return {"questions": clean}


def stage_quiz(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

STAGE: ASSESSMENT
Create 8 multiple choice questions that match the real test or skills
for "{profile.career_goal}" (exam: "{profile.government_exam}").
- Cover the subjects of this job or exam (for example English, General
  Knowledge, Pakistan Studies, Islamiat, Mathematics, or field-specific
  subjects) and include 2 questions from the student's weak areas:
  "{profile.weak_areas}".
- Mix easy, medium and hard questions.
- Only ask questions you are sure have one correct answer.
{language_rule(profile)}

Return ONLY valid JSON in exactly this format:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
      "answer": "A",
      "explanation": "Short explanation"
    }}
  ]
}}
"""
    last_error = None
    for _ in range(3):
        try:
            raw = call_ai(prompt, json_mode=True)
            quiz = parse_quiz(raw)
            context["quiz_data"] = quiz
            return (
                f"Your quiz is ready with "
                f"**{len(quiz['questions'])} questions**.\n\n"
                "Scroll down to the **AI Skill Assessment Quiz** section, "
                "answer the questions and press **Evaluate My Quiz**."
            )
        except Exception as error:
            last_error = error

    raise last_error


def stage_review(profile, context):
    prompt = f"""
Student profile:
{profile_text(profile)}
{field_rule(profile)}

Previous work:
{previous_context(context)}

STAGE: REVIEW AND REFINEMENT
Review the whole plan for "{profile.career_goal}".
Include: risks (for example too little time or weak subjects), concrete
improvements, a weekly progress checklist, how to measure progress with
mock tests, and 5 motivating, practical next steps for this student.
{language_rule(profile)}
"""
    return call_ai(prompt)


# =====================================
# FULL WORKFLOW
# =====================================

def run_full_workflow(profile, progress_callback=None):
    stages = [
        ("1. Planning", stage_planning),
        ("2. Skill Gap Analysis", stage_skill_gap),
        ("3. Learning Roadmap", stage_roadmap),
        ("4. Pakistan JobMate", stage_jobmate),
        ("5. Assessment", stage_quiz),
        ("6. Review and Refinement", stage_review),
    ]

    total = len(stages)
    context = {}
    result = {
        "success": True,
        "completed": {},
        "failed_stage": None,
        "error": None,
        "quiz_data": None,
    }

    for index, (name, function) in enumerate(stages, start=1):

        if progress_callback:
            try:
                progress_callback(index, total, name)
            except Exception:
                pass

        try:
            output = function(profile, context)
            result["completed"][name] = output
            context[name] = output

        except Exception as error:
            result["success"] = False
            result["failed_stage"] = name
            result["error"] = str(error)
            break

    result["quiz_data"] = context.get("quiz_data")

    if result["success"] and not result["quiz_data"]:
        result["success"] = False
        result["failed_stage"] = "5. Assessment"
        result["error"] = "Quiz data is missing."

    return result


# =====================================
# QUIZ EVALUATION
# =====================================

def evaluate_quiz(profile, quiz_data, answers):
    questions = quiz_data["questions"]
    score = 0
    lines = []
    wrong = []

    for i, q in enumerate(questions):
        chosen = answers.get(str(i))
        correct = q["answer"]

        if chosen == correct:
            score += 1
            lines.append(f"- Q{i+1}: ✅ Correct ({correct})")
        else:
            lines.append(
                f"- Q{i+1}: ❌ Your answer: {chosen} | "
                f"Correct: {correct}. {q.get('explanation', '')}"
            )
            wrong.append(q["question"])

    total = len(questions)
    report = f"### Score: {score}/{total}\n\n" + "\n".join(lines)

    try:
        prompt = f"""
Student profile:
{profile_text(profile)}

The student scored {score}/{total} on a quiz for "{profile.career_goal}".
Questions answered wrongly: {wrong if wrong else "none"}

Give short, encouraging feedback: strengths, topics to revise (link them
to the student's weak areas "{profile.weak_areas}"), and a 3-step
improvement plan. Do not write links.
{language_rule(profile)} Use markdown.
"""
        feedback = call_ai(prompt)
        report += "\n\n---\n### AI Feedback\n" + feedback
    except Exception as error:
        report += f"\n\n(AI feedback could not be generated: {error})"

    return report


# =====================================
# INTERVIEW EVALUATION
# =====================================

def evaluate_interview(profile, question, answer):
    prompt = f"""
You are a friendly but honest interviewer for the role
"{profile.career_goal}" in Pakistan (exam or test:
"{profile.government_exam}").

Student profile:
{profile_text(profile)}

Interview question: {question}
Student's answer: {answer}

Judge the answer the way a real interviewer or selection board for this
field would (for example a police board, ISSB, teaching panel, bank
interview or technical interview).

Give:
1. Score out of 10
2. Strengths
3. What to improve
4. A better sample answer

Do not write links.
{language_rule(profile)} Use markdown.
"""
    return call_ai(prompt)

