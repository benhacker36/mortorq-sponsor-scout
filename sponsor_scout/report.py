"""Writes the ranking as a Word document a non-programmer can read.

It opens in Word, or in Google Docs after uploading it to Google Drive.
Everything in it comes from the data. Anything we don't know is listed as
something to look up, never filled in with a guess.
"""

import os
from datetime import date
from typing import List
from urllib.parse import quote_plus

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from .scoring import DEFAULT_WEIGHTS, _FACTOR_LABELS, ScoredSponsor

# (lowest score, heading, what it means, how many get a full write-up)
SECTIONS = [
    (80, "Best matches", "Contact these first. They fit on almost everything we score.", 20),
    (65, "Good matches", "Worth contacting once the best matches are done.", 15),
    (50, "Maybe", "Something is missing or only partly fits. Do some research before reaching out.", 5),
    (0, "Weak matches", "Probably not worth the time this season.", 3),
]
ABOUT_US = "data/about_mortorq.txt"  # one fact per line
BIG = 1000              # employees
NEARBY = 50             # miles
QUICK_LINKS = 8         # names per column at the top
MAX_TABLE_ROWS = 40  # the spreadsheet has everyone; the document stays readable

_LOOK_UP = {
    "industry": "what the company does",
    "distance_tier": "how far away they are",
    "employee_count": "how big the company is",
    "prior_frc_or_stem_support": "whether they've supported FRC or STEM before",
    "existing_relationship": "whether anyone on the team knows someone there",
}
_INK = RGBColor(0x1F, 0x2A, 0x44)


def section_for(score: float) -> str:
    return next(title for lowest, title, _, _ in SECTIONS if score >= lowest)


def _distance_text(s) -> str:
    if s.distance_miles is not None:
        return f"{s.distance_miles:,} mile{'' if s.distance_miles == 1 else 's'} to the nearest team they sponsor"
    return s.distance_tier.capitalize() if s.distance_tier else "Unknown"


def _yes_no(value) -> str:
    return "Unknown" if value is None else ("Yes" if value else "No")


def _support_text(s) -> str:
    if s.teams_sponsored is not None:
        return f"Sponsors {s.teams_sponsored:,} FRC team{'' if s.teams_sponsored == 1 else 's'}"
    return _yes_no(s.prior_frc_or_stem_support)


def why_text(scored: ScoredSponsor) -> str:
    """Plain-English reasons, strongest and weakest, for one sponsor."""
    s, f = scored.sponsor, scored.factor_scores
    good, bad = [], []
    if s.industry:
        if f["industry_fit"] >= 10:
            good.append(f"{s.industry} lines up directly with robotics")
        elif f["industry_fit"] <= 2:
            bad.append(f"{s.industry} isn't closely tied to robotics")
    if f["prior_support"] >= 8:
        good.append(f"they already sponsor {s.teams_sponsored:,} FRC teams" if s.teams_sponsored
                    else "they've supported FRC or STEM before")
    elif s.teams_sponsored == 1:
        good.append("they already sponsor an FRC team")
    elif s.prior_frc_or_stem_support is False:
        bad.append("they have no history of supporting FRC or STEM")
    if f["proximity"] >= 8:
        good.append("they're active close to us" if s.distance_miles is not None else "they're local")
    elif s.distance_miles is not None and f["proximity"] <= 4:
        bad.append(f"the nearest team they sponsor is {s.distance_miles:,} miles away")
    elif s.distance_tier in ("national", "international"):
        bad.append("they aren't near us")
    if s.existing_relationship:
        good.append("we already have a connection")
    if s.employee_count is not None and f["giving_capacity"] <= 2:
        bad.append("they're very small, so a big check is unlikely")

    text = []
    if good:
        text.append("In their favor: " + _join(good) + ".")
    if bad:
        text.append("Against them: " + _join(bad) + ".")
    return " ".join(text) or "We don't know enough about this company yet to say much."


def _join(items: List[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def next_step(scored: ScoredSponsor) -> str:
    s = scored.sponsor
    if s.existing_relationship:
        return "Start with the person we already know there."
    if scored.total_score < 50:
        return "Skip for now unless someone on the team has a connection."
    if s.nearest_teams:
        team = s.nearest_teams.split(" (")[0]
        return f"Ask {team} how they got this sponsor, then reach out."
    return "Find the right contact, then send an intro email."


def quick_picks(ranked: List[ScoredSponsor]) -> dict:
    """Top-ranked companies of each kind, for the links at the top."""
    def size(x):
        return x.sponsor.employee_count

    def nearby(x):
        return x.sponsor.distance_miles is not None and x.sponsor.distance_miles <= NEARBY
    return {
        "Big (1,000+ employees)": [
            x for x in ranked if size(x) is not None and size(x) >= BIG][:QUICK_LINKS],
        "Smaller (under 1,000)": [
            x for x in ranked if size(x) is not None and size(x) < BIG][:QUICK_LINKS],
        f"Within {NEARBY} miles, size unknown": [
            x for x in ranked if size(x) is None and nearby(x)][:QUICK_LINKS],
    }


def write_report(ranked: List[ScoredSponsor], path: str, today: date = None) -> None:
    today = today or date.today()
    current = [x for x in ranked if x.sponsor.current_sponsor]
    ranked = [x for x in ranked if not x.sponsor.current_sponsor]
    doc = Document()
    _set_styles(doc)

    _bookmark(doc.add_heading("MorTorq Sponsor Report", 0), "top")
    doc.add_paragraph(f"{today:%B} {today.day}, {today.year}")

    groups = {title: [] for _, title, _, _ in SECTIONS}
    for rank, scored in enumerate(ranked, start=1):
        groups[section_for(scored.total_score)].append((rank, scored))

    picks = quick_picks(ranked)
    featured = {id(x) for column in picks.values() for x in column}
    ranks = {id(x): i for i, x in enumerate(ranked, start=1)}
    _add_quick_links(doc, picks, ranks)

    doc.add_heading("Summary", 1)
    count = len(ranked)
    doc.add_paragraph(
        f"This report ranks {count:,} {'company' if count == 1 else 'companies'} by how good a fit "
        "they are to sponsor MorTorq. Scores go from 0 to 100."
        + (f" The {len(current)} already supporting us are listed separately." if current else ""))
    _table(doc, ["Group", "Score", "Companies"], [
        [(title, "#" + _section_link(title)), score_range, f"{len(groups[title]):,}"]
        for (_, title, _, _), score_range in zip(
            SECTIONS, ("80 to 100", "65 to 79.9", "50 to 64.9", "Under 50"))], [2.6, 2.0, 1.9], numbers={2})

    doc.add_heading("Who to contact first", 2)
    _table(doc, ["Rank", "Company", "Score", "Next step"], [
        [str(i), (x.sponsor.name, f"#company_{i}"), f"{x.total_score:g}", next_step(x)]
        for i, x in enumerate(ranked[:5], start=1)], [0.6, 2.0, 0.7, 3.2], numbers={0, 2})

    if current:
        doc.add_heading("Already supporting us", 1)
        doc.add_paragraph("Don't pitch these like new leads. Thank them, keep them updated and ask about "
                          "next season.").paragraph_format.keep_with_next = True
        _table(doc, ["Company", "Industry", "Notes"], [
            [(x.sponsor.name, x.sponsor.website) if x.sponsor.website else x.sponsor.name,
             (x.sponsor.industry or "Unknown").capitalize(), x.sponsor.notes]
            for x in sorted(current, key=lambda x: x.sponsor.name)], [2.5, 1.4, 2.6])

    for _, title, meaning, details in SECTIONS:
        members = groups[title]
        _bookmark(doc.add_heading(title, 1), _section_link(title))
        if not members:
            doc.add_paragraph("No companies landed in this group.")
            continue
        doc.add_paragraph(meaning).paragraph_format.keep_with_next = True
        # Anyone linked at the top needs a write-up for the link to land on.
        written = [m for i, m in enumerate(members) if i < details or id(m[1]) in featured]
        rest = [m for i, m in enumerate(members) if i >= details and id(m[1]) not in featured]
        for rank, scored in written:
            _add_company(doc, rank, scored)
        if rest:
            doc.add_heading(f"More in {title.lower()}", 2)
            _table(doc, ["Rank", "Company", "Score", "FRC/STEM support", "Distance"], [
                [f"{rank:,}", x.sponsor.name, f"{x.total_score:g}", _support_text(x.sponsor),
                 _short_distance(x.sponsor)] for rank, x in rest[:MAX_TABLE_ROWS]],
                [0.7, 2.4, 0.7, 1.6, 1.1], numbers={0, 2})
            if len(rest) > MAX_TABLE_ROWS:
                doc.add_paragraph(
                    f"{len(rest) - MAX_TABLE_ROWS:,} more are in the ranked spreadsheet.")

    if os.path.exists(ABOUT_US):
        _bookmark(doc.add_heading("About MorTorq", 1), "about")
        doc.add_paragraph("Facts to use when writing to a sponsor:").paragraph_format.keep_with_next = True
        with open(ABOUT_US, encoding="utf-8") as f:
            for fact in filter(None, map(str.strip, f)):
                doc.add_paragraph(fact, style="List Bullet")

    _add_method(doc, any(x.sponsor.teams_sponsored is not None for x in ranked))
    doc.save(path)


def _short_distance(s) -> str:
    if s.distance_miles is not None:
        return f"{s.distance_miles:,} mi"
    return s.distance_tier.capitalize() if s.distance_tier else "Unknown"


def _add_company(doc, rank: int, scored: ScoredSponsor) -> None:
    s = scored.sponsor
    _bookmark(doc.add_heading(f"{rank}. {s.name}", 2), f"company_{rank}")
    _labelled(doc, "Score", f"{scored.total_score:g} out of 100", keep=True)
    doc.add_paragraph(why_text(scored)).paragraph_format.keep_with_next = True

    facts = {
        "industry_fit": s.industry.capitalize() if s.industry else "Unknown",
        "prior_support": _support_text(s),
        "proximity": _distance_text(s),
        "giving_capacity": f"About {s.employee_count:,} employees" if s.employee_count is not None else "Unknown",
        "relationship": _yes_no(s.existing_relationship),
    }
    _table(doc, ["What we score", "What we know", "Points"], [
        [_FACTOR_LABELS[k], facts[k], f"{scored.factor_scores[k]:.0f}/10"] for k in _FACTOR_LABELS],
        [2.4, 3.3, 0.8], numbers={2})

    if s.nearest_teams:
        _labelled(doc, "Nearest teams they sponsor", "")
        for team in s.nearest_teams.split("; "):
            doc.add_paragraph(team, style="List Bullet").paragraph_format.keep_with_next = True
    if s.city:
        _labelled(doc, "City", s.city, keep=True)
    if s.notes:
        _labelled(doc, "Notes", s.notes, keep=True)
    unknown = [_LOOK_UP[m] for m in s.missing_fields if m in _LOOK_UP]
    if unknown:
        _labelled(doc, "Look up first", _join(unknown).capitalize() + ".", keep=True)
    _labelled(doc, "Next step", next_step(scored), keep=True)
    links = doc.add_paragraph()
    if s.website:
        _link(links, "Website", s.website)
    else:
        _link(links, "Search the web", "https://www.google.com/search?q=" + quote_plus(f"{s.name} company"))
    links.add_run("  |  ")
    _link(links, "Back to top", "#top")


def _section_link(title: str) -> str:
    return "section_" + title.split()[0].lower()


def _add_quick_links(doc, picks: dict, ranks: dict) -> None:
    doc.add_heading("Quick links", 1)
    doc.add_paragraph("Click a name to jump to its write-up. Each list is in ranked order.")
    columns = list(picks.values())
    rows = [[(c[i].sponsor.name, f"#company_{ranks[id(c[i])]}") if i < len(c) else ""
             for c in columns] for i in range(max(map(len, columns)))]
    _table(doc, list(picks), rows or [["None yet"] * len(columns)], [2.1, 2.2, 2.2])
    p = doc.add_paragraph("Sections: ")
    for i, (_, title, _, _) in enumerate(SECTIONS):
        p.add_run("  |  " if i else "")
        _link(p, title, "#" + _section_link(title))
    if os.path.exists(ABOUT_US):
        p.add_run("  |  ")
        _link(p, "About MorTorq", "#about")


def _add_method(doc, live: bool) -> None:
    doc.add_heading("How the scores work", 1)
    doc.add_paragraph(
        "Each company gets 0 to 10 points on five things. Some count more than others:")
    _table(doc, ["What we score", "Share of the total"], [
        [_FACTOR_LABELS[k], f"{w:.0%}"] for k, w in DEFAULT_WEIGHTS.items()], [4.0, 2.5], numbers={1})
    doc.add_paragraph(
        "If we don't know something, it gets 5 out of 10, so a company isn't punished just because "
        "nobody has looked it up yet.")
    doc.add_heading("What to keep in mind", 1)
    if live:
        doc.add_paragraph(
            "Sponsor names come from the official team names on The Blue Alliance. They show who "
            "sponsors a team, not how much they give.", style="List Bullet")
        doc.add_paragraph(
            "Distance is measured to the nearest team a company sponsors, not to the company's "
            "own office.", style="List Bullet")
        doc.add_paragraph(
            "Names are sorted by a computer, so a person's name or a school group can slip through.",
            style="List Bullet")
    doc.add_paragraph(
        "Company size is only a rough hint at how much they could give.", style="List Bullet")
    if live:
        doc.add_paragraph("Powered by The Blue Alliance: https://www.thebluealliance.com")


# --- formatting helpers ---

def _set_styles(doc) -> None:
    for section in doc.sections:
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(1)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Arial", Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    for name, size, before in (("Title", 26, 0), ("Heading 1", 18, 20), ("Heading 2", 13, 14)):
        style = doc.styles[name]
        style.font.name, style.font.size, style.font.color.rgb = "Arial", Pt(size), _INK
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            fonts.attrib.pop(qn(f"w:{theme}"), None)
        style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(before), Pt(6)


def _bookmark(paragraph, name: str) -> None:
    """Marks a spot that links inside the document can jump to."""
    number = str(len(paragraph.part.element.findall(".//" + qn("w:bookmarkStart"))))
    start, end = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
    for tag in (start, end):
        tag.set(qn("w:id"), number)
    start.set(qn("w:name"), name)
    paragraph._p.insert(1 if paragraph._p.pPr is not None else 0, start)
    paragraph._p.append(end)


def _link(paragraph, text: str, target: str, size=None) -> None:
    """Adds a clickable link. '#name' jumps inside the document."""
    run = paragraph.add_run(text)
    run.font.color.rgb, run.font.underline = RGBColor(0x05, 0x63, 0xC1), True
    if size:
        run.font.size = size
    link = OxmlElement("w:hyperlink")
    if target.startswith("#"):
        link.set(qn("w:anchor"), target[1:])
    else:
        link.set(qn("r:id"), paragraph.part.relate_to(
            target, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
    paragraph._p.append(link)
    link.append(run._r)


def _labelled(doc, label: str, text: str, keep: bool = False) -> None:
    p = doc.add_paragraph()
    p.add_run(f"{label}: " if text else f"{label}:").bold = True
    p.add_run(text)
    p.paragraph_format.keep_with_next = keep or not text


def _table(doc, headers, rows, widths, numbers=()) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    for row_index, values in enumerate([headers] + rows):
        row = table.rows[0] if row_index == 0 else table.add_row()
        for tag in ("w:cantSplit",) + (("w:tblHeader",) if row_index == 0 else ()):
            row._tr.get_or_add_trPr().append(OxmlElement(tag))
        for i, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Inches(widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = row_index < min(len(rows), 5)
            if i in numbers:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if isinstance(value, tuple):  # (text, link)
                _link(p, *value, size=Pt(10))
                continue
            run = p.add_run(value)
            run.font.size = Pt(10)
            if row_index == 0:
                run.bold = True
                shade = OxmlElement("w:shd")
                shade.set(qn("w:val"), "clear")
                shade.set(qn("w:fill"), "E6EAF2")
                cell._tc.get_or_add_tcPr().append(shade)
    gap = doc.add_paragraph().paragraph_format
    gap.space_after, gap.keep_with_next = Pt(2), True
