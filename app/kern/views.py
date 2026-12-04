from django.db import DatabaseError, connection
from django.http import HttpRequest, HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@never_cache
@require_GET
def gezond(request: HttpRequest) -> HttpResponse:
    """Gezondheidscheck voor de bewaking (FR-OPN-04): app draait en database is bereikbaar."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return HttpResponse("fout", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
