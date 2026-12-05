import pytest

from scripts.vertaalcontrole import controleer_python, controleer_template


@pytest.mark.eis("FR-INH-04", "KWA-13")
def test_template_met_vaste_tekst_wordt_gemeld():
    assert controleer_template("<h1>Welkom</h1>") == ["Welkom"]


@pytest.mark.eis("FR-INH-04", "KWA-13")
def test_template_met_vertaalde_tekst_is_goed():
    html = (
        '{% load i18n %}<h1 class="kop">{% translate "Welkom" %}</h1>{{ naam }}'
        "{% blocktranslate %}Hallo {{ naam }}{% endblocktranslate %}<!-- notitie -->{# ook #}"
        "<script>let x = 'tekst';</script>&nbsp;12"
    )
    assert controleer_template(html) == []


@pytest.mark.eis("FR-INH-04", "KWA-13")
def test_python_met_vaste_gebruikerstekst_wordt_gemeld():
    bron = (
        "naam = models.CharField(verbose_name='Naam')\n"
        "raise ValidationError('Fout')\n"
        "messages.success(request, 'Opgeslagen')\n"
    )
    assert controleer_python(bron) == [1, 2, 3]


@pytest.mark.eis("FR-INH-04", "KWA-13")
def test_python_met_gettext_is_goed():
    bron = (
        "naam = models.CharField(verbose_name=_('Naam'))\n"
        "raise ValidationError(_('Fout'), code='fout')\n"
        "messages.success(request, _('Opgeslagen'))\n"
        "HttpResponse('ok')\n"
        "logger.error('Gids reageert niet')\n"
    )
    assert controleer_python(bron) == []
