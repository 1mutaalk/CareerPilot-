import re
import streamlit as st
from workflow import RESEARCH_SECTOR
from urllib.parse import quote_plus


def youtube(query):
    return (
        "https://www.youtube.com/results?search_query="
        + quote_plus(query)
    )


def google(query):
    return "https://www.google.com/search?q=" + quote_plus(query)


def github_search(query):
    return (
        "https://github.com/search?q="
        + quote_plus(query)
        + "&type=repositories"
    )


def split_items(text, limit=4):
    items = [
        item.strip()
        for item in re.split(r"[,\n;،]+", text or "")
        if item.strip()
    ]
    return items[:limit]


COMMISSIONS = {
    "ppsc": ("PPSC (Punjab)", "https://www.ppsc.gop.pk/"),
    "spsc": ("SPSC (Sindh)", "https://www.spsc.gov.pk/"),
    "kppsc": ("KPPSC (Khyber Pakhtunkhwa)", "https://www.kppsc.gov.pk/"),
    "bpsc": ("BPSC (Balochistan)", "https://www.bpsc.gob.pk/"),
}

PROVINCE_COMMISSION = {
    "Punjab": "ppsc",
    "Sindh": "spsc",
    "Khyber Pakhtunkhwa": "kppsc",
    "Balochistan": "bpsc",
}


def exam_links(exam, province):
    """Official apply links for the selected government target."""

    e = exam.lower()
    links = []

    if "fpsc" in e or "css" in e:
        links.append((
            "FPSC / CSS: Official Site and Apply",
            "https://www.fpsc.gov.pk/"
        ))

    for key, (label, url) in COMMISSIONS.items():
        if key in e:
            links.append((label + ": Official Site and Apply", url))

    if "pms" in e:
        key = PROVINCE_COMMISSION.get(province)
        if key:
            label, url = COMMISSIONS[key]
            links.append((
                label + ": PMS Apply (your province)",
                url
            ))
        else:
            links.append((
                "PMS: Search Official Notice",
                google(province + " PMS recruitment apply online")
            ))

    if "nts" in e:
        links.append((
            "NTS: Official Site and Apply",
            "https://www.nts.org.pk/"
        ))

    if "police" in e:
        links.append((
            "Police Recruitment (" + province + "): Search Apply Info",
            google(province + " police recruitment apply online official")
        ))

    if "army" in e or "issb" in e or "navy" in e or "paf" in e:
        links.append((
            "Pakistan Army: Join and Apply",
            "https://joinpakarmy.gov.pk/"
        ))
        links.append((
            "Pakistan Navy: Join and Apply",
            "https://joinpaknavy.gov.pk/"
        ))
        links.append((
            "Pakistan Air Force: Join and Apply",
            "https://joinpaf.gov.pk/"
        ))

    if "teach" in e:
        links.append((
            "Teaching Jobs (" + province + "): Search Apply Info",
            google(province + " teaching jobs recruitment apply online")
        ))

    if "bank" in e:
        links.append((
            "Banking Jobs Pakistan: Search Apply Info",
            google("banking jobs Pakistan apply online")
        ))

    if not links and e not in ("not applicable", ""):
        links.append((
            exam + ": Search Official Apply Info",
            google(exam + " apply online Pakistan official website")
        ))

    return links


def show_links(profile):
    """Videos, project ideas, job links and apply links."""

    goal = profile.career_goal
    weak_items = split_items(profile.weak_areas, 4)
    skill_items = split_items(profile.skills, 3)

    research = profile.target_sector == RESEARCH_SECTOR

    # ---------- LEARN WITH VIDEOS ----------

    st.subheader("📺 Learn with Videos")

    st.link_button(
        "▶️ Full Roadmap: " + goal,
        youtube(goal + (" preparation roadmap" if research else " complete roadmap Pakistan"))
    )

    st.link_button(
        "▶️ Preparation Course: " + goal,
        youtube(goal + " preparation course Urdu Hindi")
    )

    st.link_button(
        "▶️ Interview Questions: " + goal,
        youtube(goal + " interview questions and answers")
    )

    if weak_items:

        st.markdown("**Your weak areas (lectures):**")

        for weak in weak_items:
            st.link_button(
                "▶️ Learn: " + weak,
                youtube(weak + " for " + goal + " lecture Urdu")
            )

    if skill_items:

        st.markdown("**Level up your current skills:**")

        for skill in skill_items:
            st.link_button(
                "▶️ Advanced: " + skill,
                youtube(skill + " advanced tutorial")
            )

    st.link_button(
        "🎓 Free Courses and Certificates: " + goal,
        google("free online course certificate " + goal)
    )

    # ---------- PROJECT IDEAS ----------

    st.subheader("💡 Practical Project Ideas")

    st.link_button(
        "💡 Project Ideas: " + goal,
        google(goal + " practical project ideas for students")
    )

    st.link_button(
        "▶️ Project Tutorials: " + goal,
        youtube(goal + " project ideas for beginners")
    )

    st.link_button(
        "🐙 Example Projects on GitHub: " + goal,
        github_search(goal + " project")
    )

    if research:
        st.subheader("🎓 Research opportunities and applications")
        st.link_button("Explore papers", "https://scholar.google.com/scholar?q=" + quote_plus(goal))
        st.link_button("Find labs and supervisors", google(goal + " university lab faculty research"))
        st.link_button("Find calls for applications", google(goal + " university funding eligibility application"))
        st.caption(
            "These are search links. Verify eligibility, deadlines, references and "
            "funding on each university or fellowship website."
        )
        return

    # ---------- FIND JOBS ----------

    st.subheader("💼 Find Jobs")

    sector = profile.target_sector

    if sector in ("Private Sector", "Both Private and Government"):

        st.markdown("**Private sector:**")

        st.link_button(
            "🔎 LinkedIn Jobs: " + goal,
            "https://www.linkedin.com/jobs/search/?keywords="
            + quote_plus(goal) + "&location=Pakistan"
        )

        st.link_button(
            "🔎 Indeed Pakistan: " + goal,
            "https://pk.indeed.com/jobs?q=" + quote_plus(goal)
            + "&l=Pakistan"
        )

        st.link_button(
            "🔎 Rozee.pk: " + goal,
            google(goal + " jobs site:rozee.pk")
        )

        st.link_button(
            "🔎 Mustakbil.com: " + goal,
            google(goal + " jobs site:mustakbil.com")
        )

    if sector in ("Government Sector", "Both Private and Government"):

        st.markdown("**Government sector:**")

        st.link_button(
            "🏛️ National Jobs Portal (NJP)",
            "https://njp.gov.pk/"
        )

        st.link_button(
            "🏛️ Government Jobs: " + goal,
            google(goal + " government jobs Pakistan apply online")
        )

    # ---------- APPLY ----------

    st.subheader("📝 Apply Now")

    links = exam_links(profile.government_exam, profile.province)

    if links:
        for label, url in links:
            st.link_button("📝 " + label, url)
    else:
        st.write(
            "Choose a government exam in the form to see "
            "its official apply links here."
        )

    st.link_button(
        "📝 Search 'Apply Online': " + goal,
        google(goal + " jobs apply online Pakistan")
    )

    st.caption(
        "Links open official websites and search pages. Always verify "
        "vacancies, dates, age limits and eligibility on the official "
        "recruitment website before applying."
    )

