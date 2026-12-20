"""CareerPilot's six-stage AI workflow and assessment engines."""
import json
import re
from ai_core import UserProfile, call_ai, profile_text, language_rule, field_rule, previous_context


def _json_object(raw):
    raw = raw.strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("AI response did not contain a JSON object.")
    return json.loads(raw[start:end + 1])


def parse_skill_ratings(text):
    """Parse lines such as Python=4; otherwise use a conservative baseline."""
    ratings = {}
    for item in re.split(r"[,;\n]+", text or ""):
        if "=" in item or ":" in item:
            key, value = re.split(r"[=:]", item, maxsplit=1)
            try:
                score = int(value.strip())
                if key.strip() and 1 <= score <= 5:
                    ratings[key.strip().lower()] = score
            except ValueError:
                continue
    return ratings


def _current_level(skill, profile, ratings):
    key = skill.strip().lower()
    if key in ratings:
        return ratings[key]
    listed = {x.strip().lower() for x in re.split(r"[,;\n]+", profile.skills) if x.strip()}
    weak = {x.strip().lower() for x in re.split(r"[,;\n]+", profile.weak_areas) if x.strip()}
    if key in weak:
        return 1
    if key in listed:
        return 2
    return 1


def calculate_skill_metrics(competencies):
    weighted_required = weighted_current = weight_sum = 0
    gaps = []
    for item in competencies:
        required = max(1, min(5, int(item.get("required_level", 3))))
        current = max(1, min(5, int(item.get("current_level", 1))))
        weight = {"high": 3, "medium": 2, "low": 1}.get(str(item.get("priority", "medium")).lower(), 2)
        weighted_required += required * weight
        weighted_current += min(current, required) * weight
        weight_sum += required * weight
        gap = max(0, required - current)
        item["gap"] = gap
        item["gap_percent"] = round(gap / max(required, 1) * 100)
        gaps.append(gap)
    readiness = round(100 * weighted_current / weight_sum) if weight_sum else 0
    return {"readiness_score": readiness, "open_gaps": sum(1 for g in gaps if g > 0), "competencies": competencies}


def stage_planning(profile, context):
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nCreate a focused career preparation strategy for {profile.career_goal}. Include target-role expectations in Pakistan, success criteria, key focus areas, and a realistic {profile.days}-day timeline. State uncertainties and official checks. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)


def stage_skill_gap(profile, context):
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nBuild a competency framework for the target role. Return JSON only with this schema:
{{"competencies":[{{"skill":"...","required_level":1,"priority":"High|Medium|Low","rationale":"...","evidence_to_demonstrate":"...","learning_action":"..."}}]}}
Include 8-12 role-relevant competencies, not generic IT skills unless appropriate. required_level is 1-5. Prioritise the stated weak areas. Do not guess the student's current level; the app will calculate it from their self-ratings/current skill list. {language_rule(profile)}"""
    data = _json_object(call_ai(prompt, json_mode=True))
    ratings = parse_skill_ratings(profile.skill_levels)
    competencies = []
    for item in data.get("competencies", [])[:12]:
        skill = str(item.get("skill", "")).strip()
        if not skill:
            continue
        try:
            required = max(1, min(5, int(item.get("required_level", 3))))
        except (TypeError, ValueError):
            required = 3
        item["skill"] = skill
        item["required_level"] = required
        item["current_level"] = _current_level(skill, profile, ratings)
        item["priority"] = str(item.get("priority", "Medium")).title()
        competencies.append(item)
    if len(competencies) < 4:
        raise ValueError("The skill-gap analysis returned too few valid competencies. Please retry.")
    metrics = calculate_skill_metrics(competencies)
    context["skill_gap_data"] = metrics
    lines = ["## Competency scorecard", "", f"**Estimated career readiness: {metrics['readiness_score']}%**  ", f"**Competencies with gaps: {metrics['open_gaps']}**", "", "| Competency | Current / 5 | Required / 5 | Gap | Priority |", "|---|---:|---:|---:|---|"]
    for item in competencies:
        lines.append(f"| {item['skill']} | {item['current_level']} | {item['required_level']} | {item['gap']} | {item['priority']} |")
    lines += ["", "### Recommended actions"]
    for item in sorted(competencies, key=lambda x: (x['gap'], x['priority'] == 'High'), reverse=True):
        if item['gap']:
            lines.append(f"- **{item['skill']}** — {item.get('learning_action','Build and practise this competency.')} Evidence: {item.get('evidence_to_demonstrate','Complete a practical task.')} ")
    lines += ["", "> Readiness is an initial self-reported estimate, not a validated hiring prediction. Update skill ratings as you complete practical evidence."]
    return "\n".join(lines)


def stage_roadmap(profile, context):
    metrics = context.get("skill_gap_data", {})
    gap_lines = []
    for item in sorted(metrics.get("competencies", []), key=lambda x: (x.get("gap", 0), x.get("priority") == "High"), reverse=True):
        if item.get("gap", 0):
            gap_lines.append(f"- {item['skill']}: current {item['current_level']}/5, required {item['required_level']}/5, gap {item['gap']}; action: {item.get('learning_action','practice')}")
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nADAPTIVE ROADMAP. The learner has {profile.days} days and {profile.study_hours} hours/day. Use this measured gap list to allocate more time to high-priority, larger gaps:
{chr(10).join(gap_lines) or 'No structured gaps available; diagnose fundamentals first.'}
Create week-by-week plan with specific daily tasks, outputs/evidence, spaced revision, weekly checkpoints, and adjustment rules: if checkpoint score <60%, repeat foundations; 60-79%, add targeted practice; >=80%, advance. Include three career-appropriate portfolio/practical projects (beginner/intermediate/advanced), and the proof each creates for a CV/interview. Include source TYPES, not fabricated URLs. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)


def generate_adaptive_roadmap(profile, skill_gap_data, assessment_summary):
    """Refresh the roadmap after a quiz, using measured results and skill gaps."""
    gaps = []
    for item in skill_gap_data.get("competencies", []):
        if item.get("gap", 0):
            gaps.append(f"{item['skill']}: current {item['current_level']}/5, required {item['required_level']}/5, priority {item.get('priority', 'Medium')}")
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nUPDATE THE LEARNING ROADMAP using the learner's latest assessment evidence.\nCompetency gaps:\n{chr(10).join(gaps)}\nLatest quiz report and feedback:\n{assessment_summary[:6000]}\n\nCreate an updated week-by-week plan for the remaining preparation period. Allocate extra time to topics exposed by incorrect or unanswered quiz questions. Include measurable daily tasks, revision, practice outputs, and weekly checkpoints. If the learner scored below 60%, rebuild foundations; 60-79%, add targeted drills; 80% or above, advance to applied work and harder questions. Do not claim the learner has mastered a skill from one quiz. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)


def stage_jobmate(profile, context):
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nPAKISTAN JOBMATE for target {profile.career_goal}, sector {profile.target_sector}. Include relevant job titles, general eligibility categories (clearly mark as advertisement-dependent), selection stages, skills demanded, public/private pathways, CV/interview preparation, and where to verify opportunities. Refer to relevant official portals/commissions by name but do not invent current vacancies, dates or criteria. Tell user to check the latest advertisement. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)


def parse_quiz(raw):
    data = _json_object(raw)
    questions = data.get("questions", [])
    if len(questions) != 8:
        raise ValueError(f"Expected exactly 8 quiz questions; received {len(questions)}.")
    clean = []
    for idx, q in enumerate(questions, 1):
        options = q.get("options", {})
        if isinstance(options, list):
            options = {chr(65 + i): v for i, v in enumerate(options)}
        options = {str(k).strip().upper(): str(v).strip() for k, v in options.items()}
        answer = str(q.get("answer", "")).strip().upper()
        if set(options) != {"A", "B", "C", "D"} or answer not in options or not q.get("question"):
            raise ValueError(f"Question {idx} must have A-D options and a valid answer key.")
        if any(not options[k] for k in "ABCD"):
            raise ValueError(f"Question {idx} contains an empty option.")
        clean.append({"question": str(q["question"]).strip(), "options": options, "answer": answer, "explanation": str(q.get("explanation", ""))})
    return {"questions": clean}


def stage_quiz(profile, context):
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nCreate exactly 8 MCQs relevant to {profile.career_goal}, including two from the stated weak areas and a mix of difficulty. Each must have exactly four options A-D, one defensible correct answer and a short explanation. Avoid time-sensitive claims. {language_rule(profile)} Return JSON only: {{"questions":[{{"question":"...","options":{{"A":"...","B":"...","C":"...","D":"..."}},"answer":"A","explanation":"..."}}]}}"""
    quiz = parse_quiz(call_ai(prompt, json_mode=True))
    context["quiz_data"] = quiz
    return "Your validated 8-question assessment is ready. Complete it below to receive a score and targeted revision guidance."


def stage_review(profile, context):
    prompt = f"""{profile_text(profile)}\n{field_rule(profile)}\n\nReview the career plan and the measured competency gaps. Identify time risks, practical improvements, weekly milestones, and five next actions. Explain how the learner should update skill ratings using evidence. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)


def run_full_workflow(profile, progress_callback=None):
    stages = [("1. Planning", stage_planning), ("2. Skill Gap Analysis", stage_skill_gap), ("3. Learning Roadmap", stage_roadmap), ("4. Pakistan JobMate", stage_jobmate), ("5. Assessment", stage_quiz), ("6. Review and Refinement", stage_review)]
    context = {}
    result = {"success": True, "completed": {}, "failed_stage": None, "error": None, "quiz_data": None, "skill_gap_data": None}
    for index, (name, function) in enumerate(stages, 1):
        if progress_callback:
            progress_callback(index, len(stages), name)
        try:
            output = function(profile, context)
            result["completed"][name] = output
            context[name] = output
        except Exception as error:
            result.update(success=False, failed_stage=name, error=str(error))
            break
    result["quiz_data"] = context.get("quiz_data")
    result["skill_gap_data"] = context.get("skill_gap_data")
    if result["success"] and not result["quiz_data"]:
        result.update(success=False, failed_stage="5. Assessment", error="Validated quiz data is missing.")
    return result


def evaluate_quiz(profile, quiz_data, answers):
    questions = quiz_data["questions"]
    score, lines, wrong, unanswered = 0, [], [], 0
    for i, q in enumerate(questions):
        chosen = answers.get(str(i))
        correct = q["answer"]
        if chosen == correct:
            score += 1
            lines.append(f"- Q{i+1}: ✅ Correct ({correct})")
        else:
            if not chosen:
                unanswered += 1
                lines.append(f"- Q{i+1}: ⚪ Unanswered | Correct: {correct}. {q.get('explanation','')}")
            else:
                lines.append(f"- Q{i+1}: ❌ Your answer: {chosen} | Correct: {correct}. {q.get('explanation','')}")
            wrong.append(q["question"])
    total = len(questions)
    percent = round(score / total * 100) if total else 0
    report = f"### Score: {score}/{total} ({percent}%)\n\nUnanswered: {unanswered}\n\n" + "\n".join(lines)
    try:
        prompt = f"The learner scored {score}/{total} ({percent}%) for {profile.career_goal}. Incorrect/unanswered topics: {wrong}. Give strengths, precise revision priorities and an adaptive 3-step plan. {language_rule(profile)}"
        report += "\n\n---\n### AI Feedback\n" + call_ai(prompt)
    except Exception as error:
        report += f"\n\nAI feedback unavailable: {error}"
    return {"score": score, "total": total, "percent": percent, "unanswered": unanswered, "report": report}


def evaluate_interview(profile, question, answer):
    prompt = f"""You are a structured, role-specific interviewer for {profile.career_goal} in Pakistan.\n{profile_text(profile)}\nQuestion: {question}\nCandidate answer: {answer}\n\nEvaluate with a transparent 10-point rubric: relevance/understanding 0-2, accuracy/technical or role knowledge 0-3, structure/examples 0-2, communication/clarity 0-2, professionalism 0-1. Adapt the knowledge criterion to the profession. Provide criterion scores, total /10, strengths, specific improvements, a stronger sample answer, and one follow-up practice task. Do not infer voice confidence from text. {language_rule(profile)} Use Markdown."""
    return call_ai(prompt)
