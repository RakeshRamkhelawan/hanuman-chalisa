from scripts.reviewpakket import BESTANDEN, HOOFD, pakket


def test_alle_bestanden_van_het_pakket_bestaan():
    assert [p for p in BESTANDEN if not (HOOFD / p).is_file()] == []


def test_pakket_heeft_regels_vragen_en_code_maar_geen_naam():
    tekst = pakket()
    assert "Student A vraagt via een aangepast adres de reflectie van student B op" in tekst
    assert "8. Wat zou je als eerste aanvallen, en hoe?" in tekst
    assert "### `app/kern/rechten.py`" in tekst
    assert "Loes" not in tekst
