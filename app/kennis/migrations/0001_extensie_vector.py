from django.db import migrations
from pgvector.django import VectorExtension


class Migration(migrations.Migration):
    """ADR 0027: de extensie pgvector voor de kennisblokken (FR-KEN-03); de tabellen volgen later."""

    operations = [VectorExtension()]
