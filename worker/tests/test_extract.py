import pymupdf
import pytest

from app.extract import ExtractionError, clean_text, extract_pages


def make_pdf(path, pages):
    """Create a PDF; each item is the text of one page ('' = blank page)."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(path)
    return path


def test_extracts_each_page_with_its_number(tmp_path):
    pdf = make_pdf(tmp_path / "a.pdf", [
        "Introduction au projet EDIK",
        "Architecture en sept couches",
        "Conclusion et perspectives",
    ])
    pages = extract_pages(pdf)
    assert [p.number for p in pages] == [1, 2, 3]
    assert "Architecture" in pages[1].text


def test_blank_pages_are_skipped_but_numbers_are_kept(tmp_path):
    pdf = make_pdf(tmp_path / "b.pdf", ["Première page avec du texte", "", "Troisième page avec du texte"])
    assert [p.number for p in extract_pages(pdf)] == [1, 3]


def test_keeps_french_and_arabic_characters(tmp_path):
    pdf = tmp_path / "c.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_htmlbox(pymupdf.Rect(72, 72, 500, 300), "<p>Réponse à l'élève : ça marche</p><p dir='rtl'>مرحبا بكم في المشروع</p>")
    doc.save(pdf)
    text = extract_pages(pdf)[0].text
    assert "Réponse à l'élève" in text
    assert "مرحبا" in text


def test_scanned_pdf_without_text_fails_explicitly(tmp_path):
    pdf = make_pdf(tmp_path / "scan.pdf", ["", ""])
    with pytest.raises(ExtractionError, match="scanné"):
        extract_pages(pdf)


def test_non_pdf_file_fails(tmp_path):
    bad = tmp_path / "fake.pdf"
    bad.write_text("this is not a pdf")
    with pytest.raises(ExtractionError, match="PDF valide"):
        extract_pages(bad)


def test_missing_file_fails(tmp_path):
    with pytest.raises(ExtractionError, match="introuvable"):
        extract_pages(tmp_path / "absent.pdf")


def test_password_protected_pdf_fails(tmp_path):
    pdf = tmp_path / "locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Contenu confidentiel du document")
    doc.save(pdf, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret", owner_pw="owner")
    with pytest.raises(ExtractionError, match="mot de passe"):
        extract_pages(pdf)


def test_clean_text_normalizes_arabic_forms_and_ligatures():
    assert clean_text("\ufee3\ufeae\ufea3\ufe92\ufe8e") == "مرحبا"   # presentation forms
    assert clean_text("e\ufb01chier") == "efichier"                         # "ﬁ" ligature


def test_clean_text_collapses_spaces_and_blank_lines():
    assert clean_text("  a   b\x00\r\n\n\n\n  c  ") == "a b\n\nc"
