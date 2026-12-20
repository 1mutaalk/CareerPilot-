"""CareerPilot: display and export the validated Stage 3 roadmap.
Uses standard library for HTML, ReportLab for English PDF, Streamlit for UI.
No AI calls, no network requests, no calendar integration.
"""

from html import escape
from io import BytesIO

COLORS = ("#08756A", "#205B9C", "#6941A5", "#93570F")
LABELS = {
    "English": {
        "daily": "Hours / day",
        "learn": "Learn",
        "practice": "Practice",
        "review": "Review",
        "h": "h",
        "m": "m",
        "limit": "h max",
        "split": "Suggested split",
        "fallback": "Text guidance",
        "title": "Personalized learning roadmap",
        "target": "Target opportunity",
        "days": "Days",
        "hours": "Max hours",
        "phases": "Phases",
        "phase": "Phase",
        "goal": "Goal",
        "task": "Practical task",
        "milestone": "Success checkpoint",
        "resource": "Resource type",
        "portfolio": "Portfolio / research output",
        "deferred": "Defer until later",
        "note": "Time budgets are maximum available hours, not guaranteed task durations or outcomes. Verify eligibility and deadlines on official websites.",
    },
    "Urdu": {
        "daily": "روزانہ گھنٹے",
        "learn": "مطالعہ",
        "practice": "مشق",
        "review": "دہرائی",
        "h": " گھنٹے",
        "m": " منٹ",
        "limit": " گھنٹے تک",
        "split": "وقت کی تجویز کردہ تقسیم",
        "fallback": "تحریری رہنمائی",
        "title": "ذاتی تعلیمی منصوبہ",
        "target": "ہدف",
        "days": "دن",
        "hours": "زیادہ سے زیادہ گھنٹے",
        "phases": "مراحل",
        "phase": "مرحلہ",
        "goal": "مقصد",
        "task": "عملی کام",
        "milestone": "پیش رفت کا معیار",
        "resource": "وسائل",
        "portfolio": "عملی کام کا نتیجہ",
        "deferred": "بعد کے لیے",
        "note": "دستیاب وقت ایک حد ہے، کامیابی کی ضمانت نہیں۔ اہلیت اور آخری تاریخ کی تصدیق سرکاری ویب سائٹ سے کریں۔",
    },
}


def _labels(profile):
    return LABELS.get(getattr(profile, "language", "English"), LABELS["English"])


def _e(value):
    return escape(str(value), quote=True)


def _summary(roadmap, profile):
    labels = _labels(profile)
    return [
        (labels["days"], roadmap["days"]),
        (labels["daily"], roadmap["hours_per_day"]),
        (labels["hours"], roadmap["days"] * roadmap["hours_per_day"]),
        (labels["phases"], len(roadmap["phases"])),
    ]


FIELDS = (
    ("goal", "goal"),
    ("task", "task"),
    ("milestone", "milestone"),
    ("resource", "resource_type"),
)


def _split(item, labels):
    parts = []
    for activity in ("learn", "practice", "review"):
        hours, minutes = divmod(item[activity + "_min"], 60)
        duration = f"{hours}{labels['h']}" if hours else ""
        if minutes:
            duration += f" {minutes}{labels['m']}"
        parts.append(f"{labels[activity]} {duration.strip()}")
    return "  ·  ".join(parts)


def _range(item, labels):
    return (
        f"{labels['days']} {item['start_day']}–{item['end_day']}  |  "
        f"{item['max_hours']} {labels['limit']}"
    )


def build_markdown(phases, profile, portfolio="", deferred="", fallback=None):
    labels = _labels(profile)
    lines = [
        f"## {labels['title']}",
        "",
        f"**{labels['target']}**  {_e(profile.career_goal)}",
        "",
        f"**{labels['hours']}**  {profile.days * profile.study_hours}",
        "",
    ]
    for item in phases:
        lines += [
            f"### {labels['phase']} {item['phase']} — {_range(item, labels)}",
            f"{labels['split']}  {_split(item, labels)}",
            "",
        ]
        if fallback is None:
            lines.extend(f"- **{labels[label]}**  {_e(item[key])}" for label, key in FIELDS)
            lines.append("")
    if fallback is not None:
        lines += [f"## {labels['fallback']}", "", fallback]
    else:
        lines += [
            f"**{labels['portfolio']}**  {_e(portfolio)}",
            "",
            f"**{labels['deferred']}**  {_e(deferred)}",
        ]
    return "\n".join(lines)


def _report_body(roadmap, profile):
    labels = _labels(profile)
    direction = "rtl" if getattr(profile, "language", "") == "Urdu" else "ltr"
    cards = []
    for item in roadmap["phases"]:
        color = COLORS[(item["phase"] - 1) % len(COLORS)]
        fields = "".join(
            f'<div class="cp-field"><b>{_e(labels[label])}</b><span>{_e(item[key])}</span></div>'
            for label, key in FIELDS
        )
        cards.append(
            f'<section class="cp-phase" style="--accent:{color}">'
            f'<div class="cp-phase-top"><b>{labels["phase"]} {item["phase"]}</b>'
            f"<span>{_range(item, labels)}</span></div>{fields}"
            f'<div class="cp-field cp-split"><b>{labels["split"]}</b>'
            f"<span>{_split(item, labels)}</span></div></section>"
        )
    metrics = "".join(
        f"<div><strong>{value}</strong><small>{_e(label)}</small></div>"
        for label, value in _summary(roadmap, profile)
    )
    return f"""<article class="cp-report" dir="{direction}">
    <header class="cp-hero"><div class="cp-brand">CAREERPILOT / ROADMAP</div><h1>{_e(labels['title'])}</h1><p>{_e(labels['target'])}: {_e(profile.career_goal)}</p><div class="cp-metrics">{metrics}</div></header>
    <div class="cp-timeline">{''.join(cards)}</div>
    <section class="cp-outcome"><b>{_e(labels['portfolio'])}</b><p>{_e(roadmap['portfolio'])}</p></section>
    <section class="cp-defer"><b>{_e(labels['deferred'])}</b><p>{_e(roadmap['deferred'])}</p></section>
    <p class="cp-note">{_e(labels['note'])}</p></article>"""


CSS = """
.cp-report{font-family:system-ui,-apple-system,"Segoe UI",Arial,sans-serif; color:#14283d;background:#f4f8fc;padding:18px;border-radius:16px;line-height:1.5;overflow-wrap:anywhere;max-width:900px;margin:auto;}
.cp-report *{box-sizing:border-box}.cp-report .cp-hero{background:#10283d;color:#fff;padding:24px;border-radius:12px;margin-bottom:18px;}
.cp-report .cp-brand{font-size:11px;letter-spacing:1.5px;color:#7ce5d6;font-weight:700}.cp-report h1{color:#fff!important;font-size:clamp(21px,4vw,32px);line-height:1.2;margin:12px 0 6px;padding:0;}.cp-report .cp-hero p{color:#cbd5e1;margin:0 0 16px;font-size:14px;}
.cp-report .cp-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;border-top:1px solid #446078;padding-top:12px}.cp-report .cp-metrics strong{display:block;font-size:25px;color:#7ce5d6}.cp-report .cp-metrics small{display:block;color:#cbd5e1;font-size:12px;}
.cp-report .cp-phase{border-inline-start:5px solid var(--accent);background:white;border-radius:9px;padding:15px 17px;margin:0 0 13px;box-shadow:0 2px 8px #14283d0c;break-inside:avoid;}
.cp-report .cp-phase-top{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;color:var(--accent);border-bottom:1px solid #e2e8f0;padding-bottom:8px;margin-bottom:10px;font-size:13px}.cp-report .cp-field{display:grid;grid-template-columns:minmax(90px,130px) 1fr;gap:8px;margin-top:6px;font-size:14px}.cp-report .cp-field b{color:#29445b;font-size:12px;}.cp-report .cp-field span{color:#14283d;}
.cp-report .cp-outcome,.cp-report .cp-defer{border-radius:9px;padding:14px 17px;margin-top:12px;break-inside:avoid;}.cp-report .cp-outcome{background:#dff6ef;color:#135e54}.cp-report .cp-defer{background:#fff2dc;color:#784d17}.cp-report .cp-outcome p,.cp-report .cp-defer p{margin:5px 0 0;font-size:14px;color:inherit}.cp-report .cp-note{font-size:11px;color:#516477;margin:16px 0 0;}
.cp-report .cp-split{border-top:1px solid #e2e8f0;padding-top:8px;margin-top:10px}
.cp-report .cp-split span{color:var(--accent);font-weight:600;font-size:13px}
.cp-report[dir=rtl]{text-align:right;line-height:1.9}
@media(max-width:500px){.cp-report .cp-metrics{grid-template-columns:1fr 1fr}.cp-report .cp-field{grid-template-columns:1fr;gap:0}.cp-report{padding:9px}.cp-report .cp-hero{padding:16px}}
@media print{@page{size:A4;margin:14mm}body{margin:0!important;background:white!important}.cp-report{padding:0;background:white;max-width:none}.cp-report *{print-color-adjust:exact;-webkit-print-color-adjust:exact}.cp-report .cp-phase{box-shadow:none;border-top:1px solid #e2e8f0;border-bottom:1px solid #e2e8f0}.cp-report .cp-hero{break-inside:avoid}.cp-print{display:none!important}}
"""


def build_html(roadmap, profile):
    lang = "ur" if getattr(profile, "language", "") == "Urdu" else "en"
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CareerPilot roadmap</title><style>{CSS}</style></head><body style="background:#e7eef5;margin:20px">'
        + _report_body(roadmap, profile)
        + "</body></html>"
    ).encode("utf-8")


def _pdf_text(value):
    # Built-in PDF fonts do not support all writing systems. Preserve text via HTML
    # instead of silently replacing unsupported characters.
    value = str(value).translate(
        str.maketrans(
            {
                "—": "-",
                "–": "-",
                "−": "-",
                "→": "to",
                "\u202f": " ",
                "\u00a0": " ",
                "≥": ">=",
                "≤": "<=",
                "≈": "~",
                "•": "-",
            }
        )
    )
    value.encode("cp1252")
    return escape(value)


def build_pdf(roadmap, profile):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        KeepTogether,
    )

    if getattr(profile, "language", "") == "Urdu":
        raise ValueError("Use the Unicode HTML report for Urdu.")
    C = colors.HexColor
    navy, teal, muted = "#10283D", "#0D9488", "#516477"
    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=38,
        rightMargin=38,
        topMargin=48,
        bottomMargin=42,
        title="CareerPilot | Personalized Learning Roadmap",
        author="CareerPilot",
    )
    w = doc.width - 12
    styles = {
        "brand": ParagraphStyle(
            "brand", fontName="Helvetica-Bold", fontSize=9, leading=13, textColor=C("#7CE5D6")
        ),
        "title": ParagraphStyle(
            "title", fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=colors.white
        ),
        "target": ParagraphStyle(
            "target", fontName="Helvetica", fontSize=11, leading=15, textColor=C("#D6E5F0")
        ),
        "metric": ParagraphStyle(
            "metric", fontName="Helvetica-Bold", fontSize=23, leading=25, textColor=C("#7CE5D6")
        ),
        "smallwhite": ParagraphStyle(
            "smallwhite", fontName="Helvetica", fontSize=10, leading=13, textColor=C("#D6E5F0")
        ),
        "head": ParagraphStyle(
            "head", fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=C(navy)
        ),
        "tag": ParagraphStyle(
            "tag", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=C(muted)
        ),
        "label": ParagraphStyle(
            "label", fontName="Helvetica-Bold", fontSize=9, leading=13, textColor=C("#29445B")
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=C(navy),
            splitLongWords=1,
        ),
        "note": ParagraphStyle(
            "note", fontName="Helvetica", fontSize=9, leading=13, textColor=C(muted)
        ),
    }

    def p(text, style):
        return Paragraph(_pdf_text(text), styles[style])

    def base_table(rows, widths, bg):
        t = Table(rows, colWidths=widths, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), C(bg)),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return t

    labels = _labels(profile)
    hero = base_table(
        [
            [p("CAREERPILOT / PERSONALIZED STRATEGY", "brand")],
            [p("Your learning roadmap", "title")],
            [p("Target: " + str(profile.career_goal), "target")],
        ],
        [w],
        navy,
    )
    hero.setStyle(
        TableStyle([("TOPPADDING", (0, 0), (0, 0), 14), ("BOTTOMPADDING", (0, -1), (0, -1), 12)])
    )
    metrics = base_table(
        [
            [p(value, "metric") for label, value in _summary(roadmap, profile)],
            [p(label, "smallwhite") for label, value in _summary(roadmap, profile)],
        ],
        [w / 4] * 4,
        navy,
    )
    metrics.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.6, C("#446078")),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 14),
            ]
        )
    )
    story = [KeepTogether([hero, metrics]), Spacer(1, 16)]
    for item in roadmap["phases"]:
        color = COLORS[(item["phase"] - 1) % len(COLORS)]
        heading = Paragraph(
            f'<font color="{color}">PHASE {item["phase"]}</font> &nbsp; {_pdf_text(_range(item, labels))}',
            styles["head"],
        )
        rows = [[heading, ""]] + [
            [p(labels[label], "label"), p(item[key], "body")] for label, key in FIELDS
        ]
        rows.append([p(labels["split"], "label"), p(_split(item, labels), "tag")])
        t = base_table(rows, [118, w - 118], "#F4F8FC")
        t.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 0), (1, 0)),
                    ("LINEBELOW", (0, 0), (1, 0), 0.5, C("#D8E3EE")),
                    ("LINEBEFORE", (0, 0), (0, -1), 4, C(color)),
                    ("TOPPADDING", (0, 0), (1, 0), 10),
                    ("BOTTOMPADDING", (0, -1), (1, -1), 9),
                ]
            )
        )
        story.extend([KeepTogether([t]), Spacer(1, 11)])
    for label, key, bg, accent in [
        ("portfolio", "portfolio", "#E0F5EF", "#0D9488"),
        ("deferred", "deferred", "#FFF3DE", "#A86515"),
    ]:
        t = base_table([[p(labels[label], "head")], [p(roadmap[key], "body")]], [w], bg)
        t.setStyle(
            TableStyle(
                [
                    ("LINEBEFORE", (0, 0), (0, -1), 4, C(accent)),
                    ("TOPPADDING", (0, 0), (0, 0), 9),
                    ("BOTTOMPADDING", (0, -1), (0, -1), 9),
                ]
            )
        )
        block = [t, Spacer(1, 10)]
        if key == "deferred":
            block.append(p(labels["note"], "note"))
        story.append(KeepTogether(block))

    def page(canvas, doc):
        width, height = A4
        canvas.saveState()
        canvas.setStrokeColor(C("#D8E3EE"))
        canvas.line(38, height - 31, width - 38, height - 31)
        canvas.setFillColor(C(teal))
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(38, height - 24, "CAREERPILOT")
        canvas.setFillColor(C(muted))
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(width - 38, height - 24, "LEARNING ROADMAP")
        canvas.line(38, 32, width - 38, 32)
        canvas.drawString(38, 19, "AI-generated guidance | Review before acting")
        canvas.drawRightString(width - 38, 19, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=page, onLaterPages=page)
    return out.getvalue()


def show_roadmap_report(result, profile):
    """Return True when structured roadmap rendered; otherwise caller uses old Markdown."""
    import streamlit as st

    roadmap = result.get("roadmap_data")
    if not roadmap or profile is None:
        return False
    st.html("<style>" + CSS + "</style>" + _report_body(roadmap, profile))
    col1, col2 = st.columns(2)
    try:
        pdf = build_pdf(roadmap, profile)
        col1.download_button(
            "Download roadmap PDF",
            data=pdf,
            file_name="CareerPilot-Roadmap.pdf",
            mime="application/pdf",
            key="cp_pdf_download",
        )
    except (ImportError, UnicodeEncodeError, ValueError):
        col1.caption(
            "PDF unavailable for this language or configuration. Open the HTML report and choose Print → Save as PDF."
        )
    except Exception:
        col1.caption("PDF could not be generated. Use the HTML report instead.")
    col2.download_button(
        "Download formatted HTML",
        data=build_html(roadmap, profile),
        file_name="CareerPilot-Roadmap.html",
        mime="text/html",
        key="cp_html_download",
    )
    return True
