from django.contrib.auth.hashers import Argon2PasswordHasher


class Argon2idHasher(Argon2PasswordHasher):
    """SEC-AUT-02 met de minimale instelling van OWASP (m=19 MiB, t=2, p=1).

    Django's standaard (100 MiB per controle) past niet: vier gelijktijdige logins vullen dan
    de geheugengrens van de app (512 MB, E7 §1).
    """

    memory_cost = 19_456
    time_cost = 2
    parallelism = 1
