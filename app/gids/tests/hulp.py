"""Een nep-Mistral voor de tests van de gids, ook gebruikt door de browsertest. Er gaat nooit
een echte aanroep naar Mistral: `httpx.post` wordt vervangen en elk verzoek wordt bewaard."""

from typing import Any

import httpx
from django.utils import timezone

from accounts.models import Gebruiker
from kennis.models import AFMETING

# De soorten die Mistral Moderation teruggeeft (gezien op test, 7 december 2026).
SOORTEN = (
    "sexual",
    "hate_and_discrimination",
    "violence_and_threats",
    "dangerous",
    "criminal",
    "selfharm",
    "health",
    "financial",
    "law",
    "pii",
)


def eenheid(as_: int) -> list[float]:
    """Een vector die langs één as wijst: zo ligt de cosine-afstand tussen twee vast."""
    return [1.0 if i == as_ else 0.0 for i in range(AFMETING)]


class NepMistral:
    def __init__(self) -> None:
        self.verzoeken: list[dict[str, Any]] = []
        self.fout: Exception | None = None
        self.status = 200
        self.antwoord: Any = "Hanuman is de **dienaar** van Rama."
        self.vector = eenheid(0)
        # Soorten die de nep-moderatie aanzet, voor de vraag en voor het antwoord.
        self.afgekeurd_vraag: set[str] = set()
        self.afgekeurd_antwoord: set[str] = set()

    def __call__(self, url: str, **opties: Any) -> httpx.Response:
        self.verzoeken.append({"url": url, **opties})
        if self.fout:
            raise self.fout
        verzoek = httpx.Request("POST", url)
        if url.endswith("/embeddings"):
            data = [
                {"index": i, "embedding": self.vector} for i in range(len(opties["json"]["input"]))
            ]
            return httpx.Response(self.status, json={"data": data}, request=verzoek)
        if url.endswith("/chat/moderations"):
            invoer = opties["json"]["input"]
            aan = (
                self.afgekeurd_antwoord
                if invoer[-1]["role"] == "assistant"
                else self.afgekeurd_vraag
            )
            soorten = {soort: soort in aan for soort in SOORTEN}
            uitslag = {
                "categories": soorten,
                "category_scores": {s: float(w) for s, w in soorten.items()},
            }
            return httpx.Response(self.status, json={"results": [uitslag]}, request=verzoek)
        gegevens = {
            "model": "mistral-small-2603",
            "choices": [{"message": {"role": "assistant", "content": self.antwoord}}],
            "usage": {"prompt_tokens": 1200, "completion_tokens": 80},
        }
        return httpx.Response(self.status, json=gegevens, request=verzoek)

    @property
    def moderaties(self) -> list[dict[str, Any]]:
        return [v for v in self.verzoeken if v["url"].endswith("/chat/moderations")]

    @property
    def chat(self) -> list[dict[str, Any]]:
        return [v for v in self.verzoeken if v["url"].endswith("/chat/completions")]


def geef_toestemming(gebruiker: Gebruiker) -> None:
    Gebruiker.objects.filter(pk=gebruiker.pk).update(gids_toestemming_op=timezone.now())
