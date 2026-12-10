from datetime import date

from docx import Document
from docx.oxml.ns import qn

from sponsor_scout.cli import run
from sponsor_scout.models import Sponsor
from sponsor_scout.report import MAX_TABLE_ROWS, quick_picks, section_for, why_text, write_report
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
    tables = Document(str(report)).tables
    contact_first = next(t for t in tables if t.rows[0].cells[-1].text == "Next step")
    assert [r.cells[1].text for r in contact_first.rows] == ["Company", "Lead"]
    assert out.read_text().splitlines()[-1].startswith(",Ours")


def test_every_link_inside_the_report_lands_somewhere(tmp_path):
    leads = [Sponsor(name=f"Giant {i}", industry="aerospace", employee_count=9000,
                     prior_frc_or_stem_support=True, distance_miles=i) for i in range(30)]
    leads += [Sponsor(name="Corner Shop", industry="aerospace", employee_count=12,
                      prior_frc_or_stem_support=True, distance_miles=40),
              Sponsor(name="Local Mystery", distance_miles=10)]
    path = str(tmp_path / "r.docx")
    write_report(rank_sponsors(leads), path)
    body = Document(path).element.body
    places = [b.get(qn("w:name")) for b in body.iter(qn("w:bookmarkStart"))]
    links = [a for a in (h.get(qn("w:anchor")) for h in body.iter(qn("w:hyperlink"))) if a]
    assert links and set(links) <= set(places)
    assert len(places) == len(set(places))
    # Corner Shop ranks below the write-up cutoff but is linked at the top.
    assert any("Corner Shop" in h for h in headings(path))


def test_quick_picks_split_by_size():
    big, small, unknown, far = [Sponsor(name=n, employee_count=e, distance_miles=m) for n, e, m in (
        ("Big", 1000, 5), ("Small", 999, 5), ("Unknown", None, 50), ("Far", None, 51))]
    columns = list(quick_picks(rank_sponsors([big, small, unknown, far])).values())
    assert [[x.sponsor.name for x in c] for c in columns] == [["Big"], ["Small"], ["Unknown"]]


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
