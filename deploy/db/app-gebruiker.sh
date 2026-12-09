#!/bin/sh
# Eigen databasegebruiker voor de app (ASVS V13.2.2, #153, ADR 0038): geen superuser, alleen
# eigenaar van de eigen tabellen. Zo kan een aanvaller die ooit een fout in de app vindt niet bij
# de rest van PostgreSQL (andere databases, opdrachten op de server via COPY … PROGRAM).
#
# Draait vanzelf bij een lege database (docker-entrypoint-initdb.d). Op een bestaande database
# één keer met de hand, als superuser (docs/server.md): het is herhaalbaar.
#   docker compose exec -T db sh /docker-entrypoint-initdb.d/app-gebruiker.sh </dev/null
set -eu
: "${APP_DB_WACHTWOORD:?zet APP_DB_WACHTWOORD in .env}"

psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v wachtwoord="$APP_DB_WACHTWOORD" <<'SQL'
SELECT 'CREATE ROLE hanuman_app LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'hanuman_app')
\gexec
ALTER ROLE hanuman_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'wachtwoord';
-- pgvector maakt alleen een superuser aan; de migratie kennis.0001 slaat hem dan over.
CREATE EXTENSION IF NOT EXISTS vector;
ALTER SCHEMA public OWNER TO hanuman_app;
-- Bestaande tabellen en views gaan over naar de app; reeksen van id-kolommen gaan vanzelf mee.
DO $$
DECLARE r record;
BEGIN
    FOR r IN
        SELECT format('ALTER %s %I.%I OWNER TO hanuman_app',
                      CASE c.relkind WHEN 'v' THEN 'VIEW' WHEN 'm' THEN 'MATERIALIZED VIEW' ELSE 'TABLE' END,
                      n.nspname, c.relname) AS opdracht
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm')
          AND pg_get_userbyid(c.relowner) <> 'hanuman_app'
          AND NOT EXISTS (SELECT FROM pg_depend d WHERE d.objid = c.oid AND d.deptype = 'e')
    LOOP
        EXECUTE r.opdracht;
    END LOOP;
END
$$;
SQL
echo "hanuman_app: klaar"
