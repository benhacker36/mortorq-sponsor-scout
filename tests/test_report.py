from datetime import date

from docx import Document

from sponsor_scout.cli import run
from sponsor_scout.models import Sponsor
from sponsor_scout.report import MAX_TABLE_ROWS, section_for, why_text, write_report
from sponsor_scout.scoring import rank_sponsors, score_sponsor


def headings(path):
    return [p.text for p in Document(str(path)).paragraphs if p.style.name.startswith("Heading")]


def test_section_cutoffs():
    assert [section_for(s) for s in (100, 80, 79.9, 65, 50, 49.9, 0)] == [
        "Best matches", "Best matches", "Good matches", "Good matches", "Maybe",
        "Weak matches", "Weak matches"]


def test_report_has_every_section_and_company(tmp_path):
    report = str(tmp_path / "r.docx")
    assert run("data/sample_sponsors.csv", str(tmp_path / "r.csv"), report) == 0
    found = headings(report)
    for title in ("Best matches", "Good matches", "Maybe", "Weak matches"):
        assert title in found
    assert "1. Cascade Manufacturing Co" in found


def test_unknown_facts_are_listed_not_invented(tmp_path):
    sponsor = Sponsor(name="Mystery Co", missing_fields=["industry", "employee_count"])
    path = str(tmp_path / "r.docx")
    write_report([score_sponsor(sponsor)], path, date(2026, 12, 10))
    text = "\n".join(p.text for p in Document(path).paragraphs)
    assert "December 10, 2026" in text
    assert "Look up first: What the company does and how big the company is." in text


def test_current_sponsors_are_not_pitched(tmp_path):
    # Regression test: Gene Haas Foundation already sponsors us, but the
    # report used to list it under "Who to contact first".
    source = tmp_path / "in.csv"
    source.write_text("name,industry,current_sponsor\nOurs,aerospace,true\nLead,retail,\n")
    out, report = tmp_path / "o.csv", tmp_path / "r.docx"
    assert run(str(source), str(out), str(report)) == 0
    found = headings(report)
    assert "Already supporting us" in found and "1. Lead" in found
    assert not any("Ours" in h for h in found)
    assert "Ours" not in [r.cells[1].text for r in Document(str(report)).tables[1].rows]
    assert out.read_text().splitlines()[-1].startswith(",Ours")


def test_long_lists_are_capped(tmp_path):
    path = str(tmp_path / "r.docx")
    write_report(rank_sponsors([Sponsor(name=f"Co {i}") for i in range(500)]), path)
    assert max(len(t.rows) for t in Document(path).tables) == MAX_TABLE_ROWS + 1


def test_why_text_gives_both_sides():
    text = why_text(score_sponsor(Sponsor(
        name="X", industry="aerospace", prior_frc_or_stem_support=True, teams_sponsored=6,
        distance_miles=2400)))
    assert "already sponsor 6 FRC teams" in text
    assert "2,400 miles away" in text
