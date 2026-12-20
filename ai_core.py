import os
import time
from dataclasses import dataclass

from groq import Groq

MODEL = "openai/gpt-oss-120b"


# =====================================
# USER PROFILE
# =====================================

@dataclass
class UserProfile:
    name: str
    education: str
    experience: str
    province: str
    career_goal: str
    target_sector: str
    government_exam: str
    skills: str
    weak_areas: str
    study_hours: int
    days: int
    language: str = "English"


# =====================================
# GROQ HELPERS
# =====================================

SYSTEM_PROMPT = (
    "You are an expert career counsellor and exam preparation mentor "
    "for students in Pakistan. You can guide students of ANY field: "
    "IT, engineering, medical, police, army, teaching, banking, law, "
    "business, science and more. You know Pakistani job markets, "
    "public service commissions (FPSC, PPSC, SPSC, KPPSC, BPSC), NTS, "
    "police recruitment, ISSB and other tests. Be practical, honest "
    "and specific. Never invent vacancies, dates, salaries, syllabus "
    "details you are unsure about, or website links."
)


def get_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "Groq API Key is missing! Add it in Streamlit Secrets."
        )
    return Groq(api_key=api_key)


def call_ai(prompt, json_mode=False, retries=2):
    client = get_client()
    last_error = None

    for _ in range(retries + 1):
        try:
            kwargs = {
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.6,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = client.chat.completions.create(**kwargs)
            return response.choices[0].message.content
        except Exception as error:
            last_error = error
            time.sleep(2)

    raise last_error


def profile_text(profile):
    return f"""
Name: {profile.name}
Education / field: {profile.education}
Experience level: {profile.experience}
Province: {profile.province}
Career goal / target job: {profile.career_goal}
Preferred sector: {profile.target_sector}
Government job / exam target: {profile.government_exam}
Current skills: {profile.skills}
Weak areas / weak subjects: {profile.weak_areas}
Daily study hours: {profile.study_hours}
Available days: {profile.days}
"""


def language_rule(profile):
    if profile.language == "Urdu":
        return "Write the whole response in simple Urdu (Urdu script)."
    return "Write the whole response in clear, simple English."


def field_rule(profile):
    return f"""
IMPORTANT RULES:
- The student's target is "{profile.career_goal}". Adapt EVERYTHING to
  this exact field and job in Pakistan. Do not assume the student is
  from IT unless the goal is an IT job.
- Use the student's current skills and weak areas. Weak subjects must
  get extra priority and extra study time.
- For non-technical jobs (police, army, teaching, banking, civil
  service) include the real requirements such as written test subjects,
  physical or medical tests, interview and documents, if applicable.
- Do NOT write any website links or URLs. The app shows links separately.
- Do NOT invent vacancies, dates, ages, fees or salaries. If you are
  unsure, say that the student must verify on the official website.
"""


def previous_context(context):
    parts = []
    for stage, text in context.items():
        if isinstance(text, str):
            parts.append(f"### {stage}\n{text[:2500]}")
    return "\n\n".join(parts)

