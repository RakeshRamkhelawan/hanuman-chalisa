import pytest
from django.db import connection

pytestmark = [pytest.mark.django_db, pytest.mark.eis("FR-KEN-03")]

AFMETING = 1024  # Mistral Embed (ADR 0027)


def als_vector(getallen: list[float]) -> str:
    return "[" + ",".join(str(g) for g in getallen) + "]"


def test_extensie_vector_staat_aan_na_de_migraties():
    with connection.cursor() as cursor:
        cursor.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        assert cursor.fetchone() is not None


def test_vector_gaat_heel_heen_en_terug_en_zoeken_op_afstand_werkt():
    # pgvector bewaart float32 en schrijft de kortste tekst die daar weer op uitkomt.
    dichtbij = [i / AFMETING for i in range(AFMETING)]
    veraf = [1.0] * AFMETING
    with connection.cursor() as cursor:
        cursor.execute(f"CREATE TEMP TABLE blok (naam text, inbedding vector({AFMETING}))")
        cursor.execute(
            "INSERT INTO blok VALUES ('dichtbij', %s), ('veraf', %s)",
            [als_vector(dichtbij), als_vector(veraf)],
        )
        cursor.execute("SELECT inbedding::text FROM blok WHERE naam = 'dichtbij'")
        terug = [float(g) for g in cursor.fetchone()[0].strip("[]").split(",")]
        cursor.execute(
            "SELECT naam FROM blok ORDER BY inbedding <-> %s::vector LIMIT 1",
            [als_vector([0.0] * AFMETING)],
        )
        assert cursor.fetchone()[0] == "dichtbij"
    assert terug == pytest.approx(dichtbij, abs=1e-7)
