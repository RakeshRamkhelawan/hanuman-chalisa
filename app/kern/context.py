from django.conf import settings
from django.http import HttpRequest


def donatie(_request: HttpRequest) -> dict[str, str]:
    """Doneerlink voor de voettekst (FR-OPN-03): alleen een https-adres, anders geen link."""
    url = settings.DONATIE_URL
    return {"donatie_url": url if url.startswith("https://") else ""}
