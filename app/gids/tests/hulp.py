"""Een nep-Mistral voor de tests van de gids, ook gebruikt door de browsertest. Er gaat nooit
een echte aanroep naar Mistral: `httpx.post` wordt vervangen en elk verzoek wordt bewaard."""

from typing import Any

import httpx
from django.utils import timezone

from accounts.models import Gebruiker
from kennis.models import AFMETING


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
        gegevens = {
            "model": "mistral-small-2603",
            "choices": [{"message": {"role": "assistant", "content": self.antwoord}}],
            "usage": {"prompt_tokens": 1200, "completion_tokens": 80},
        }
        return httpx.Response(self.status, json=gegevens, request=verzoek)

    @property
    def chat(self) -> list[dict[str, Any]]:
        return [v for v in self.verzoeken if v["url"].endswith("/chat/completions")]


def geef_toestemming(gebruiker: Gebruiker) -> None:
    Gebruiker.objects.filter(pk=gebruiker.pk).update(gids_toestemming_op=timezone.now())
