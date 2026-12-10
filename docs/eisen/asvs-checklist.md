# ASVS-checklist (OWASP ASVS 5.0.0, niveau 2)

Deze checklist loopt alle eisen van OWASP ASVS 5.0.0 af die voor niveau 1 en 2 gelden: 253 eisen. Eisen van alleen niveau 3 staan er niet in. De vertaling naar deze app staat in `E4-beveiliging.md` (ADR 0020). Ingevuld op 8 december 2026 voor de verificatie vóór livegang (issue #54).

Elke eis heeft één van vier statussen:

- **voldaan**: de app voldoet, met bewijs: een test (`app/…/test_x.py::test_naam`), een instelling, een ADR of een SEC-nummer.
- **n.v.t.**: de eis gaat over iets wat de app niet heeft; de reden staat erbij.
- **bewust afwijkend**: de app doet het bewust anders, met reden en ADR (akkoord van Loes).
- **open**: nog niet aangetoond of nog niet geregeld; erbij staat wat ontbreekt of wat nagegaan moet worden.

De eisen staan in eigen woorden, kort samengevat; de volledige tekst staat in de ASVS zelf. "Gemeten" verwijst naar de controle op https://test.hanumanchalisa.nl van 8 december 2026 (headers, https en TLS). De OWASP ZAP-aanvalsscan (drie rondes, `deploy/zap/scan.sh`) staat in het testverslag van de PR van #54.

## Telling

| Status | Aantal |
| --- | --- |
| voldaan | 151 |
| n.v.t. | 91 |
| bewust afwijkend | 4 |
| open | 7 |
| **Totaal** | **253** |

## V1 Codering en sanitisatie

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V1.1.1 | Invoer één keer naar een standaardvorm decoderen, vóór verdere verwerking | voldaan | Django decodeert URL en formulieren één keer; de app decodeert zelf alleen base64 in `kern/middleware.py::testomgeving_wachtwoord`, met `validate=True` |
| V1.1.2 | Uitvoer pas op het laatste moment coderen, of door de interpreter zelf | voldaan | Automatische escaping van Django-templates (SEC-INV-02); het opmaakfilter escapet eerst en zet daarna alleen eigen tags: `app/leerpad/tests/test_vers.py::test_opmaak_escapet_eerst` |
| V1.2.1 | Uitvoer coderen passend bij de context (HTML, attribuut, CSS, header) | voldaan | Autoescape van Django; geen inline scripts of stijlen: `app/kern/tests/test_beveiliging.py::test_templates_zonder_inline_scripts_of_stijlen`; antwoord van de gids als tekst: `app/gids/tests/test_gids.py::test_antwoord_als_platte_tekst_en_de_opdracht_nooit_zichtbaar` |
| V1.2.2 | Onbetrouwbare data in URL's coderen; alleen veilige protocollen | voldaan | Links via `{% url %}` en `reverse`; de donatielink alleen met https: `app/kern/tests/test_openbaar.py::test_geen_donatielink_zonder_https_adres` |
| V1.2.3 | JavaScript en JSON veilig opbouwen | voldaan | Geen eigen JavaScript en geen dynamisch opgebouwde scripts; JSON alleen via `json.dumps` (`privacy/views.py::downloaden`) |
| V1.2.4 | Databasevragen geparametriseerd of via een ORM | voldaan | SEC-INV-03: de ORM van Django; de enige eigen SQL (`kern/middleware.py::_tel`, `kern/views.py::gezond`) gebruikt parameters of vaste tekst |
| V1.2.5 | Geen injectie in besturingssysteemopdrachten | voldaan | Alleen `app/backup.py` start processen: vaste argumentlijsten, zonder shell |
| V1.2.6 | Geen LDAP-injectie | n.v.t. | De app gebruikt geen LDAP |
| V1.2.7 | Geen XPath-injectie | n.v.t. | De app gebruikt geen XML of XPath |
| V1.2.8 | LaTeX veilig instellen | n.v.t. | De app gebruikt geen LaTeX |
| V1.2.9 | Speciale tekens in reguliere expressies escapen | voldaan | Het enige patroon met variabele delen escapet die met `re.escape` (`leerpad/views.py::woordstukken`); de delen komen uit de leerinhoud, niet van gebruikers |
| V1.3.1 | HTML uit editors saneren met een bekende bibliotheek | n.v.t. | De app neemt geen HTML aan; alle tekst van gebruikers wordt geëscapet (SEC-INV-02) |
| V1.3.2 | Geen `eval` of andere dynamische code-uitvoering | voldaan | Geen `eval` of `exec` in de code; CSP zonder `unsafe-eval`: `app/kern/tests/test_beveiliging.py::test_csp_alleen_eigen_site_zonder_inline` |
| V1.3.3 | Data voor een gevaarlijke context saneren en inkorten | voldaan | Vraag aan de gids hooguit 1000 tekens en zonder eigen markeringen (SEC-INV-06): `app/gids/tests/test_gids.py::test_vraag_hooguit_1000_tekens`, `app/gids/tests/test_gids.py::test_misleidende_tekst_blijft_gemarkeerd_bronmateriaal` |
| V1.3.4 | SVG van gebruikers saneren | n.v.t. | Geen SVG van gebruikers; de QR-code maakt de server zelf (`accounts/views.py::_qr`) |
| V1.3.5 | Markdown, CSS en dergelijke van gebruikers saneren of uitzetten | voldaan | Het eigen opmaakfilter escapet eerst en kent alleen nadruk en lijstjes: `app/leerpad/tests/test_vers.py::test_opmaak_escapet_eerst`; antwoorden van de gids als platte tekst (SEC-INV-05) |
| V1.3.6 | SSRF voorkomen met een allowlist | n.v.t. | Gebruikers geven nergens een adres op; externe adressen staan vast in de instellingen (`MISTRAL_BASE_URL`, `EMAIL_HOST`, de opslag in `compose.yml`) |
| V1.3.7 | Geen templates bouwen uit onbetrouwbare invoer | voldaan | Templates alleen uit bestanden; mails alleen met toegestane velden: `app/meldingen/tests/test_mail.py::test_mail_weigert_een_veld_dat_niet_mag` |
| V1.3.8 | JNDI veilig gebruiken | n.v.t. | Geen Java of JNDI |
| V1.3.9 | Inhoud saneren vóór memcache | n.v.t. | Geen memcache; de cache is een databasetabel van Django |
| V1.3.10 | Formatstrings veilig gebruiken | voldaan | Formatstrings zijn vaste vertaalteksten; invoer komt er alleen als waarde in (`%` met een dict) |
| V1.3.11 | Invoer saneren vóór de mailserver (SMTP/IMAP) | voldaan | Adressen via `EmailField`; Django weigert regeleinden in mailheaders; alleen toegestane velden: `app/meldingen/tests/test_mail.py::test_mail_weigert_een_veld_dat_niet_mag` |
| V1.4.1 | Geheugenveilige tekst- en geheugenbewerkingen | n.v.t. | Python is geheugenveilig; geen eigen C-code |
| V1.4.2 | Integer-overflow voorkomen | n.v.t. | Gehele getallen in Python lopen niet over; velden in de database hebben een vast type |
| V1.4.3 | Vrijgegeven geheugen niet meer gebruiken | n.v.t. | Python ruimt geheugen zelf op; geen eigen C-code |
| V1.5.1 | XML-parsers streng instellen (geen XXE) | n.v.t. | De app verwerkt geen XML |
| V1.5.2 | Veilig deserialiseren | voldaan | Geen pickle; sessies met de JSON-serializer van Django; YAML alleen met `yaml.safe_load`, uit de repository (`kennis/documenten.py`) |

## V2 Validatie en bedrijfslogica

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V2.1.1 | Documentatie beschrijft de invoerregels per gegeven | voldaan | E7 §5 (velden met type en lengte), SEC-INV-01 |
| V2.1.2 | Documentatie beschrijft hoe samenhangende velden kloppen | n.v.t. | Geen samenhangende velden (zoals postcode en plaats) |
| V2.1.3 | Grenzen van de bedrijfslogica gedocumenteerd, per gebruiker en voor de hele app | voldaan | Gids: E7 §4 en §8, SEC-GDS-01 (per student, nieuw account, totaal); aanmelden en herstel: SEC-AUT-12; de hele site: SEC-SRV-02 |
| V2.2.1 | Invoer positief valideren (lijst, patroon, bereik) | voldaan | Django-formulieren met type, lengte en keuzelijst: `app/accounts/tests/test_aanmelden.py::test_te_lange_naam_en_onbekende_herkomst_geweigerd` |
| V2.2.2 | Validatie op de server, niet alleen in de browser | voldaan | SEC-INV-01: alle validatie in Django-formulieren op de server; zelfde test |
| V2.2.3 | Combinaties van velden zijn redelijk | n.v.t. | Geen samenhangende velden (zie V2.1.2) |
| V2.3.1 | Stappen in de vaste volgorde, zonder overslaan | voldaan | De code komt pas na het wachtwoord en geldt 5 minuten: `app/accounts/tests/test_tweestap.py::test_zonder_code_niet_ingelogd_en_met_code_wel`, `app/accounts/tests/test_tweestap.py::test_halve_inlog_verloopt_na_5_minuten`; volgorde van de gids (SEC-GDS-01): `app/gids/tests/test_gids.py::test_zonder_toestemming_geen_vraag` |
| V2.3.2 | Gedocumenteerde grenzen ook afdwingen | voldaan | `app/gids/tests/test_gids.py::test_21e_vraag_van_een_student_geweigerd_zonder_aanroep`, `app/gids/tests/test_gids.py::test_6e_vraag_van_een_nieuw_account_geweigerd_zonder_aanroep`, `app/gids/tests/test_gids.py::test_501e_vraag_van_alle_studenten_samen_geweigerd_zonder_aanroep`, `app/accounts/tests/test_aanmelden.py::test_zesde_aanmelding_per_ip_binnen_het_uur_geweigerd` |
| V2.3.3 | Een handeling slaagt helemaal of wordt teruggedraaid | voldaan | `transaction.atomic` bij het gebruik van links, account maken en tweestap uitzetten (`accounts/views.py`), het opslaan van een gidsantwoord (`gids/vraag.py`) en account verwijderen (`privacy/gegevens.py`) |
| V2.3.4 | Beperkte middelen kunnen niet dubbel geboekt worden | n.v.t. | De app heeft geen beperkte middelen zoals plaatsen of tijdsloten |
| V2.4.1 | Bescherming tegen geautomatiseerd misbruik | voldaan | Snelheidslimiet per IP-adres (ADR 0029, 0037): `app/kern/tests/test_snelheidslimiet.py::test_boven_de_limiet_volgt_429`; lokveld bij aanmelden: `app/accounts/tests/test_aanmelden.py::test_ingevuld_lokveld_geeft_geen_account_maar_wel_een_nette_pagina`; daglimieten van de gids (V2.3.2). Over IPv6: zie V15.3.4 |

## V3 Beveiliging van de webfrontend

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V3.2.1 | De browser toont inhoud niet in een verkeerde context | voldaan | `nosniff` en een juist Content-Type: `app/kern/tests/test_beveiliging.py::test_overige_beveiligingsheaders`; de download als bijlage: `app/privacy/tests/test_privacy.py::test_download_bevat_alles_van_mij_en_niets_van_een_ander` |
| V3.2.2 | Tekst als tekst tonen, niet als HTML | voldaan | Autoescape van Django; antwoord van de gids als platte tekst: `app/gids/tests/test_gids.py::test_antwoord_als_platte_tekst_en_de_opdracht_nooit_zichtbaar`; geen eigen JavaScript dat HTML invoegt |
| V3.3.1 | Cookies met `Secure` en het voorvoegsel `__Host-` of `__Secure-` | voldaan | Sessie- en CSRF-cookie heten op productie en test `__Host-sessionid` en `__Host-csrftoken`, met `Secure` (`config/settings/prod.py`; rooktest op test 8 december 2026). Het apparaatcookie van de leraar heet via https `__Host-apparaat` (`accounts/apparaat.py::cookienaam`, #152): `app/accounts/tests/test_leraar.py::test_cookie_alleen_via_https_als_de_sessiecookie_dat_ook_is` |
| V3.3.2 | SameSite per cookie passend bij het doel | voldaan | `Lax` voor sessie, CSRF en apparaat (`config/settings/base.py`, `accounts/middleware.py`): `app/accounts/tests/test_inloggen.py::test_nieuwe_sessie_id_en_veilige_cookie` |
| V3.3.3 | Voorvoegsel `__Host-` tenzij de cookie met andere hosts gedeeld wordt | voldaan | Alle drie de cookies hebben `__Host-` (zie V3.3.1): `app/accounts/tests/test_leraar.py::test_cookie_alleen_via_https_als_de_sessiecookie_dat_ook_is` |
| V3.3.4 | Cookies die scripts niet nodig hebben krijgen `HttpOnly` | voldaan | Sessie- en apparaatcookie met `HttpOnly`: `app/accounts/tests/test_inloggen.py::test_nieuwe_sessie_id_en_veilige_cookie`, `accounts/middleware.py::apparaatcookie` |
| V3.4.1 | HSTS op elk antwoord, minstens een jaar, met subdomeinen | voldaan | Gemeten: `max-age=31536000; includeSubDomains`; `app/kern/tests/test_beveiliging.py::test_productie_alleen_https_met_lange_hsts` (SEC-HDR-01) |
| V3.4.2 | CORS-header vast of tegen een allowlist | n.v.t. | De app zet geen `Access-Control-Allow-Origin`; er is geen CORS |
| V3.4.3 | CSP die alleen vertrouwde bronnen laadt en uitvoert | voldaan | Gemeten (SEC-HDR-02); `app/kern/tests/test_beveiliging.py::test_csp_alleen_eigen_site_zonder_inline`, `app/kern/tests/test_browser.py::test_geen_meldingen_van_de_csp` |
| V3.4.4 | `X-Content-Type-Options: nosniff` op elk antwoord | voldaan | Gemeten; `app/kern/tests/test_beveiliging.py::test_overige_beveiligingsheaders` |
| V3.4.5 | Referrer-Policy tegen lekken naar derden | voldaan | Gemeten: `strict-origin-when-cross-origin`; zelfde test |
| V3.4.6 | `frame-ancestors` in de CSP van elk antwoord | voldaan | Gemeten: `frame-ancestors 'none'`, plus `X-Frame-Options: DENY`; `app/kern/tests/test_beveiliging.py::test_csp_alleen_eigen_site_zonder_inline` |
| V3.5.1 | Zonder CORS-preflight: verzoeken controleren op herkomst | voldaan | CSRF-token op elk POST-verzoek, ook met HTMX (SEC-HDR-04): `app/kern/tests/test_beveiliging.py::test_verzoek_zonder_csrf_token_wordt_geweigerd`, `app/leerpad/tests/test_vers.py::test_afronden_vraagt_een_csrf_token` |
| V3.5.2 | Met CORS-preflight: geen omweg zonder preflight | n.v.t. | De app steunt niet op preflight (zie V3.5.1) |
| V3.5.3 | Gevoelige functies niet via GET | voldaan | E7 §6: wijzigingen alleen met POST; `app/accounts/tests/test_inloggen.py::test_uitloggen_alleen_met_post`. Een laag openen zet hem via GET op "gelezen" (FR-VRS-03); dat is niet gevoelig |
| V3.5.4 | Aparte apps op aparte hostnamen | voldaan | Test en productie elk op een eigen hostnaam; Kindstem op een eigen domein (`docs/server.md`) |
| V3.5.5 | postMessage alleen van vertrouwde herkomst | n.v.t. | Geen eigen JavaScript en geen postMessage |
| V3.7.1 | Alleen ondersteunde, veilige technieken in de browser | voldaan | Server-side HTML met HTMX (ADR 0018); geen plug-ins |
| V3.7.2 | Automatisch doorsturen naar een ander domein alleen via een allowlist | voldaan | `next` alleen naar de eigen site (`url_has_allowed_host_and_scheme`): `app/accounts/tests/test_inloggen.py::test_next_alleen_naar_de_eigen_site` |

## V4 API's en webdiensten

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V4.1.1 | Elk antwoord met inhoud heeft een kloppend Content-Type met charset | voldaan | Pagina's, de download, 400, 401, 429 en `/gezond` hebben `charset=utf-8` (`kern/views.py::gezond`, #54); statische bestanden via WhiteNoise met charset (gemeten op test: `text/css; charset="utf-8"`) |
| V4.1.2 | Alleen browser-eindpunten sturen http door naar https | n.v.t. | Er zijn alleen browser-eindpunten en `/gezond`, dat de bewaking via https aanroept; http geeft 308 naar https (gemeten) |
| V4.1.3 | Headers van een tussenlaag zijn niet door de gebruiker te vervalsen | voldaan | De app neemt de laatste waarde van `X-Forwarded-For`, die Caddy zet (`kern/logboek.py::klant_ip`): `app/kern/tests/test_snelheidslimiet.py::test_vervalst_eerste_adres_helpt_niet` |
| V4.2.1 | Alle lagen bepalen het einde van een HTTP-bericht op dezelfde manier (geen request smuggling) | voldaan | Getest op test (8 december 2026) met ruwe verzoeken via TLS: dubbele `Content-Length` en `Transfer-Encoding` met een spatie geven 400 van Caddy, dubbele `Transfer-Encoding` 501; `Content-Length` samen met `chunked` komt als één verzoek bij de app aan (403 van de CSRF-controle). Caddy (Go) stuurt het verzoek opnieuw opgebouwd door naar Gunicorn 27.0.1 |
| V4.3.1 | GraphQL beschermd tegen dure, diep geneste vragen | n.v.t. | Geen GraphQL |
| V4.3.2 | GraphQL-introspectie uit in productie | n.v.t. | Geen GraphQL |
| V4.4.1 | WebSockets alleen over TLS (WSS) | n.v.t. | Geen WebSockets (HTMX zonder ws-uitbreiding) |
| V4.4.2 | Origin controleren bij de WebSocket-handshake | n.v.t. | Geen WebSockets |
| V4.4.3 | Eigen WebSocket-tokens volgen de sessie-eisen | n.v.t. | Geen WebSockets |
| V4.4.4 | WebSocket-tokens via de ingelogde https-sessie verkrijgen | n.v.t. | Geen WebSockets |

## V5 Bestanden

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V5.1.1 | Toegestane soorten en groottes per upload gedocumenteerd | n.v.t. | Geen bestandsuploads (SEC-INV-04) |
| V5.2.1 | Alleen bestanden aannemen die de app aankan | n.v.t. | Geen bestandsuploads (SEC-INV-04) |
| V5.2.2 | Extensie en inhoud van een bestand controleren | n.v.t. | Geen bestandsuploads (SEC-INV-04) |
| V5.2.3 | Archieven controleren op uitgepakte grootte en aantal bestanden | n.v.t. | Geen bestandsuploads (SEC-INV-04) |
| V5.3.1 | Geüploade bestanden niet als code uitvoeren | n.v.t. | Geen bestandsuploads (SEC-INV-04) |
| V5.3.2 | Bestandspaden uit interne gegevens, niet uit namen van gebruikers | n.v.t. | Geen bestandsbewerking met invoer van gebruikers; de imports lezen vaste mappen uit de repository |
| V5.4.1 | Bij een download zelf de bestandsnaam kiezen in Content-Disposition | voldaan | Vaste naam `hanumanchalisa-mijn-gegevens.json` (`privacy/views.py::downloaden`): `app/privacy/tests/test_privacy.py::test_download_bevat_alles_van_mij_en_niets_van_een_ander` |
| V5.4.2 | Bestandsnamen in headers coderen | voldaan | Alleen die vaste ASCII-naam (`privacy/views.py::downloaden`) |
| V5.4.3 | Bestanden van onbetrouwbare bronnen scannen op virussen | n.v.t. | Geen bestanden van gebruikers (SEC-INV-04) |

## V6 Inloggen (authenticatie)

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V6.1.1 | Documentatie: hoe afremmen en anti-automatisering het inloggen beschermen | voldaan | SEC-AUT-03, SEC-AUT-11, SEC-AUT-12, SEC-SRV-02; ADR 0025, 0029 |
| V6.1.2 | Gedocumenteerde lijst van contextwoorden die niet in wachtwoorden mogen | voldaan | De lijst staat in E4 bij SEC-AUT-01: hanuman, chalisa, sanskritisetu (ook hanumanchalisa valt eronder). Code: `accounts/wachtwoord.py::Contextwoorden` (#152) |
| V6.1.3 | Alle inlogroutes samen gedocumenteerd, met hun sterkte | voldaan | E4 §AUT en E7 §6: wachtwoord, code of herstelcode, herstellink, wachtwoordbevestiging voor het beheerscherm; ADR 0023, 0035 |
| V6.2.1 | Wachtwoord minstens 8 tekens (15 aanbevolen) | voldaan | Minstens 12, voor de leraar 16 (SEC-AUT-01, SEC-AUT-09): `app/accounts/tests/test_aanmelden.py::test_te_kort_of_veelgebruikt_wachtwoord_geweigerd`, `app/accounts/tests/test_leraar.py::test_leraar_heeft_minstens_16_tekens_nodig_student_12` |
| V6.2.2 | De gebruiker kan het wachtwoord wijzigen | voldaan | `app/accounts/tests/test_account.py::test_wachtwoord_wijzigen_vraagt_het_huidige_en_laat_andere_sessies_vervallen` |
| V6.2.3 | Wijzigen vraagt het huidige en het nieuwe wachtwoord | voldaan | Zelfde test (SEC-AUT-08) |
| V6.2.4 | Toetsen tegen minstens de 3000 meest gebruikte wachtwoorden | voldaan | `CommonPasswordValidator` (20.000 wachtwoorden) in `AUTH_PASSWORD_VALIDATORS`: `app/accounts/tests/test_aanmelden.py::test_te_kort_of_veelgebruikt_wachtwoord_geweigerd` |
| V6.2.5 | Geen eisen aan soorten tekens | voldaan | Alleen lengte en de lijst (`config/settings/base.py`, SEC-AUT-01) |
| V6.2.6 | Wachtwoordvelden met `type=password` | voldaan | `PasswordInput` in `accounts/forms.py` en `kern/beheer.py` |
| V6.2.7 | Plakken en wachtwoordmanagers toegestaan | voldaan | `autocomplete="current-password"` en `"new-password"` (`accounts/forms.py`); geen script dat plakken blokkeert (geen eigen JavaScript) |
| V6.2.8 | Het wachtwoord precies zo controleren als ingevoerd | voldaan | `strip=False` op elk wachtwoordveld (`accounts/forms.py`, `kern/beheer.py`); Argon2 kapt niet af |
| V6.2.9 | Wachtwoorden van minstens 64 tekens mogelijk | voldaan | `max_length=128` voor een nieuw wachtwoord (`accounts/forms.py`) |
| V6.2.10 | Geen verplichte periodieke wijziging | voldaan | Wachtwoorden hebben geen verloopdatum (`accounts/models.py`) |
| V6.2.11 | De lijst van contextwoorden wordt gebruikt | voldaan | `Contextwoorden` staat in `AUTH_PASSWORD_VALIDATORS` en werkt bij aanmelden, nieuw wachtwoord en wachtwoord wijzigen: `app/accounts/tests/test_aanmelden.py::test_te_kort_of_veelgebruikt_wachtwoord_geweigerd` |
| V6.2.12 | Toetsen tegen gelekte wachtwoorden | voldaan | Een lokale lijst van 46.227 gelekte wachtwoorden van 12 tekens of meer (SecLists top 1 miljoen en Django's lijst; Django's lijst alleen had er 194), zonder externe dienst (E7 §11, #154): `app/accounts/tests/test_aanmelden.py::test_gelekt_wachtwoord_buiten_de_lijst_van_django_geweigerd` |
| V6.3.1 | Afremmen van raden en credential stuffing volgens de documentatie | voldaan | `app/accounts/tests/test_inloggen.py::test_student_wacht_na_5_en_is_geblokkeerd_na_10_foute_pogingen`, `app/accounts/tests/test_inloggen.py::test_leraar_wacht_na_3_en_is_een_uur_geblokkeerd_na_5_met_mail`, `app/accounts/tests/test_inloggen.py::test_ip_adres_geblokkeerd_na_10_foute_pogingen_op_verschillende_adressen` |
| V6.3.2 | Geen standaardaccounts zoals "admin" | voldaan | Geen vooraf aangemaakte accounts; een rol zet alleen `manage.py zet_rol`: `app/accounts/tests/test_gebruiker.py::test_alleen_het_beheercommando_zet_de_rol`; testaccounts niet op productie: `app/accounts/tests/test_inloggen.py::test_testaccount_niet_op_productie_en_niet_te_kort` |
| V6.3.3 | Meerstapsverificatie verplicht om in te loggen | bewust afwijkend | Verplicht voor leraren (ADR 0035): `app/begeleiding/tests/test_begeleiding.py::test_een_leraar_zonder_tweestap_ziet_geen_studentgegevens`. Een keuze voor studenten en de beheerder (ADR 0023, SEC-AUT-05), met compenserende maatregelen (SEC-AUT-09 t/m 11, SEC-SES-04, SEC-TOE-04) |
| V6.3.4 | Geen ongedocumenteerde inlogroutes; overal dezelfde sterkte | voldaan | Elke view heeft een regel: `app/kern/tests/test_rechten.py::test_elke_view_heeft_een_regel_behalve_het_beheerscherm`; geen `/admin/`: `app/kern/tests/test_beheer.py::test_geen_beheerscherm_op_admin_en_zonder_beheer_pad`; een herstellink logt niet in, dus de code blijft nodig (`accounts/views.py::wachtwoord_nieuw`) |
| V6.4.1 | Begincodes willekeurig, volgens het beleid en kort geldig | voldaan | Bevestigingslink van 256 bits (`secrets.token_urlsafe(32)`), 24 uur, eenmalig: `app/accounts/tests/test_bevestigen.py::test_link_na_24_uur_ongeldig`, `app/accounts/tests/test_gebruiker.py::test_token_alleen_als_hash_en_eenmalig_binnen_geldigheid`. De app maakt geen beginwachtwoorden |
| V6.4.2 | Geen wachtwoordhints of geheime vragen | voldaan | Komen niet voor in het datamodel (`accounts/models.py`) |
| V6.4.3 | Wachtwoordherstel omzeilt de tweestapsverificatie niet | voldaan | Na herstel volgt gewoon inloggen, met code (`accounts/views.py::wachtwoord_nieuw`); `app/accounts/tests/test_herstel.py::test_herstellink_werkt_een_keer_en_beeindigt_alle_sessies` |
| V6.4.4 | Bij verlies van een factor de identiteit even sterk vaststellen als bij inschrijving | voldaan | Telefoon kwijt: herstelcodes. Telefoon én codes kwijt: procedure in P08 "Tweestap kwijt": verzoek vanaf het adres van het account, bevestiging via een nieuwe mail naar dat adres, voor een leraar ook een gesprek, uitzetten na akkoord van Loes met een regel in het beveiligingslog (#154) |
| V6.5.1 | Herstelcodes en TOTP-codes maar één keer bruikbaar | voldaan | Herstelcode: `app/accounts/tests/test_tweestap.py::test_herstelcode_werkt_een_keer`; TOTP: django-otp weigert een al gebruikte tijdstap (`last_t`) |
| V6.5.2 | Opzoekgeheimen onder 112 bits opslaan met een wachtwoordhash en salt | voldaan | Herstelcodes hebben 112 bits (28 hexadecimale tekens, `accounts/models.py::Herstelcode.maak`, #152); dan is SHA-256 zonder salt toegestaan. Oudere codes van 64 bits blijven geldig tot ze gebruikt of vervangen zijn: `app/accounts/tests/test_tweestap.py::test_aanzetten_pas_na_een_goede_code_met_eenmalig_getoonde_herstelcodes` |
| V6.5.3 | Codes en TOTP-sleutels uit een cryptografisch veilige bron | voldaan | `secrets.token_hex` voor herstelcodes (`accounts/models.py`); `os.urandom` via django-otp voor de TOTP-sleutel |
| V6.5.4 | Opzoekgeheimen minstens 20 bits | voldaan | Herstelcodes van 64 bits (`accounts/models.py::Herstelcode`) |
| V6.5.5 | Codes en TOTP hebben een vaste levensduur | voldaan | TOTP: stap van 30 seconden met één stap speling (standaard van django-otp); de halve inlog geldt 5 minuten: `app/accounts/tests/test_tweestap.py::test_halve_inlog_verloopt_na_5_minuten` |
| V6.6.1 | Sms of telefoon alleen met een gecontroleerd nummer | n.v.t. | Geen sms of telefoon |
| V6.6.2 | Out-of-band-codes horen bij één inlogverzoek | n.v.t. | Geen out-of-band-tweestapsverificatie; de links per mail horen elk bij één account en één doel (`Token.soort`) |
| V6.6.3 | Out-of-band-codes afgeremd tegen raden | n.v.t. | Geen out-of-band-tweestapsverificatie; mails met links zijn wel afgeremd (SEC-AUT-12) |
| V6.8.1 | Bij meerdere identity providers geen identiteit te vervalsen | n.v.t. | Geen externe identity provider (ADR 0006) |
| V6.8.2 | Handtekeningen op inlogverklaringen (JWT, SAML) altijd controleren | n.v.t. | Geen externe identity provider |
| V6.8.3 | SAML-verklaringen maar één keer verwerken | n.v.t. | Geen SAML |
| V6.8.4 | Sterkte en moment van inloggen bij een identity provider controleren | n.v.t. | Geen externe identity provider |

## V7 Sessies

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V7.1.1 | Duur bij inactiviteit en maximale sessieduur gedocumenteerd en onderbouwd | voldaan | SEC-SES-03 en SEC-SES-04; onderbouwing voor de leraar in ADR 0023 |
| V7.1.2 | Gedocumenteerd hoeveel gelijktijdige sessies een account mag hebben | voldaan | SEC-SES-06 in E4: geen maximum, elke sessie vervalt los (SEC-SES-03/04/05); besluit Loes 9 december 2026 (#154) |
| V7.1.3 | Federatieve sessiesystemen (SSO) gedocumenteerd | n.v.t. | Geen SSO |
| V7.2.1 | Sessietokens op de server controleren | voldaan | Sessies in de database van Django (SEC-SES-01) |
| V7.2.2 | Dynamische sessietokens, geen vaste sleutels | voldaan | Sessies in de database van Django, per inlog een nieuwe sleutel |
| V7.2.3 | Referentietokens uniek, cryptografisch willekeurig, minstens 128 bits | voldaan | Sessiesleutel van Django: 32 tekens uit `secrets` (ruim 128 bits) |
| V7.2.4 | Nieuw sessietoken bij inloggen en bij herauthenticatie | voldaan | Inloggen: `app/accounts/tests/test_inloggen.py::test_nieuwe_sessie_id_en_veilige_cookie`. Wachtwoordbevestiging voor het beheerscherm: `cycle_key()` in `kern/beheer.py::bevestigen` (#152), `app/kern/tests/test_beheer.py::test_leraar_komt_erin_na_bevestiging_van_het_wachtwoord` |
| V7.3.1 | Uitloggen na inactiviteit | voldaan | `app/accounts/tests/test_inloggen.py::test_student_zonder_ingelogd_blijven_na_2_uur_stilte_uitgelogd`, `app/accounts/tests/test_inloggen.py::test_leraar_na_30_minuten_stilte_en_na_8_uur_uitgelogd` |
| V7.3.2 | Absolute maximale sessieduur | voldaan | `app/accounts/tests/test_inloggen.py::test_student_met_ingelogd_blijven_14_dagen`, `app/accounts/tests/test_inloggen.py::test_leraar_na_30_minuten_stilte_en_na_8_uur_uitgelogd` |
| V7.4.1 | Na uitloggen of verlopen is de sessie onbruikbaar | voldaan | `app/accounts/tests/test_inloggen.py::test_inloggen_en_uitloggen` (SEC-SES-05) |
| V7.4.2 | Alle sessies eindigen als een account geblokkeerd of verwijderd wordt | voldaan | `app/begeleiding/tests/test_begeleiding.py::test_blokkeren_eigen_student_kan_niet_meer_inloggen`, `app/privacy/tests/test_privacy.py::test_verwijderen_laat_geen_rij_van_de_student_achter` |
| V7.4.3 | Na wijziging van een factor de keuze om andere sessies te beëindigen | voldaan | Na een nieuw wachtwoord vervallen alle andere sessies vanzelf: `app/accounts/tests/test_account.py::test_wachtwoord_wijzigen_vraagt_het_huidige_en_laat_andere_sessies_vervallen`. Bij tweestap aan- of uitzetten een vinkje, standaard aan: `app/accounts/tests/test_sessies.py::test_tweestap_wijzigen_logt_andere_apparaten_alleen_met_vinkje_uit` (#155) |
| V7.4.4 | Uitloggen zichtbaar op elke pagina na inloggen | voldaan | Een knop Uitloggen in de voettekst van `templates/basis.html` op elke pagina na inloggen, ook de leraarsschermen (#152): `app/accounts/tests/test_account.py::test_uitloggen_op_elke_pagina_na_inloggen` |
| V7.4.5 | Beheerder kan sessies van één gebruiker of van iedereen beëindigen | voldaan | Op de pagina van een student en bij Aanmeldingen, alleen voor de beheerder, zonder te blokkeren: `app/accounts/tests/test_sessies.py::test_beheerder_logt_een_student_of_iedereen_uit_zonder_blokkeren`, `app/accounts/tests/test_sessies.py::test_gewone_leraar_kan_niemand_uitloggen` (#155) |
| V7.5.1 | Opnieuw volledig inloggen vóór wijziging van gevoelige accountgegevens | voldaan | Wachtwoord en e-mail wijzigen vragen het wachtwoord (SEC-AUT-08). Tweestap aanzetten vraagt het wachtwoord, uitzetten het wachtwoord én een code; elke wijziging mailt het adres van het account (#152): `app/accounts/tests/test_tweestap.py::test_aanzetten_pas_na_een_goede_code_met_eenmalig_getoonde_herstelcodes`, `app/accounts/tests/test_tweestap.py::test_uitzetten_alleen_met_het_goede_wachtwoord_en_een_code` |
| V7.5.2 | De gebruiker ziet de actieve sessies en kan ze beëindigen | voldaan | Mijn account, "Ingelogde apparaten": browser en systeem, laatst actief, uitloggen per apparaat of alle andere; de sessiesleutel staat niet in de pagina: `app/accounts/tests/test_sessies.py::test_mijn_account_toont_apparaten_en_logt_er_een_uit`, `app/accounts/tests/test_sessies.py::test_uitloggen_op_alle_andere_apparaten` (#155) |
| V7.6.1 | Sessies tussen app en identity provider volgens documentatie | n.v.t. | Geen federatie |
| V7.6.2 | Een sessie ontstaat alleen na toestemming of een eigen handeling | n.v.t. | Geen federatie. Een sessie ontstaat alleen via het inlogformulier; bevestig- en herstellinks loggen niet in (`accounts/views.py`) |

## V8 Toegangscontrole (autorisatie)

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V8.1.1 | Documentatie van toegangsregels per functie en per gegeven | voldaan | E7 §6 (routes en rechten), E2 §3, SEC-TOE-01 t/m 05, ADR 0007, 0035 |
| V8.1.2 | Documentatie van toegangsregels per veld (lezen en schrijven) | voldaan | SEC-TOE-03 (de leraar ziet geen niet-gedeelde reflecties, gidsgesprekken of wachtwoordgegevens); de rol is niet bewerkbaar (E7 §5, FR-ACC-10) |
| V8.2.1 | Functies alleen met expliciete rechten | voldaan | `app/kern/tests/test_rechten.py::test_middleware_weigert_een_view_zonder_regel`, `app/kern/tests/test_rechten.py::test_student_tegen_leraar` |
| V8.2.2 | Gegevens alleen voor wie er recht op heeft (IDOR) | voldaan | `app/kern/tests/test_rechten.py::test_student_a_tegen_student_b`, `app/begeleiding/tests/test_begeleiding.py::test_een_leraar_ziet_alleen_de_eigen_studenten`, `app/reflecties/tests/test_reflecties.py::test_student_b_kan_niets_met_een_reflectie_van_a` |
| V8.2.3 | Velden alleen voor wie er recht op heeft | voldaan | `app/begeleiding/tests/test_begeleiding.py::test_detail_toont_pad_en_gedeelde_reflecties_maar_niets_privés`, `app/accounts/tests/test_gebruiker.py::test_geen_formulier_kan_de_rol_tonen_of_opslaan` |
| V8.3.1 | Toegang afdwingen op de server, niet in de browser | voldaan | ADR 0007; `kern/rechten.py` en `kern/middleware.py::Rechtencontrole` (SEC-TOE-01) |
| V8.4.1 | Scheiding tussen tenants | n.v.t. | Geen multi-tenant-app. De scheiding tussen leraren is wel getest: `app/begeleiding/tests/test_begeleiding.py::test_een_leraar_ziet_alleen_de_eigen_studenten` |

## V9 Zelfstandige tokens

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V9.1.1 | Handtekening of MAC van een token controleren vóór gebruik | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.1.2 | Alleen algoritmen van een allowlist voor tokens | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.1.3 | Sleutels voor tokens alleen uit vooraf ingestelde bronnen | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.2.1 | Een token alleen binnen de geldigheidsduur accepteren | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.2.2 | Soort en doel van een token controleren | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.2.3 | Alleen tokens voor deze dienst accepteren (audience) | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |
| V9.2.4 | Audience in tokens als één sleutel voor meerdere doelgroepen geldt | n.v.t. | Geen zelfstandige tokens (zoals JWT); sessies staan in de database (SEC-SES-01) |

## V10 OAuth en OIDC

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V10.1.1 | Tokens alleen naar onderdelen die ze nodig hebben | n.v.t. | Geen OAuth of OIDC: inloggen alleen met e-mail en wachtwoord (ADR 0006) |
| V10.1.2 | Waarden van de autorisatieserver alleen uit een flow van dezelfde sessie | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.2.1 | OAuth-client beschermd tegen CSRF (PKCE, state) | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.2.2 | Verdediging tegen mix-up bij meerdere autorisatieservers | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.3.1 | Resource server accepteert alleen tokens voor zichzelf | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.3.2 | Resource server beslist op basis van de claims in het token | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.3.3 | Gebruiker herkennen aan claims die niet hergebruikt worden | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.3.4 | Sterkte en moment van inloggen uit het token controleren | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.1 | Redirect-URI's exact vergelijken met een allowlist per client | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.2 | Autorisatiecode maar één keer bruikbaar | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.3 | Autorisatiecode kort geldig | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.4 | Per client alleen de nodige grants | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.5 | Hergebruik van refresh tokens voorkomen | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.6 | PKCE verplicht bij de code grant | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.7 | Risico van dynamische clientregistratie beperken | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.8 | Refresh tokens met een absolute vervaldatum | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.9 | Tokens intrekbaar door de gebruiker | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.10 | Vertrouwelijke clients authenticeren bij backchannel-verzoeken | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.4.11 | Client krijgt alleen de nodige scopes | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.5.1 | Hergebruik van ID-tokens voorkomen (nonce) | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.5.2 | Gebruiker herkennen aan de vaste `sub`-claim | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.5.3 | Metadata van een nagemaakte autorisatieserver weigeren | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.5.4 | ID-token alleen voor deze client (audience) | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.5.5 | Back-channel-uitloggen beschermd tegen misbruik | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.6.1 | OpenID Provider staat alleen veilige response modes toe | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.6.2 | OpenID Provider beschermd tegen gedwongen uitloggen | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.7.1 | Toestemming van de gebruiker per autorisatieverzoek | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.7.2 | Duidelijke uitleg bij het vragen om toestemming | n.v.t. | Geen OAuth of OIDC (ADR 0006) |
| V10.7.3 | Gebruiker kan gegeven toestemmingen bekijken en intrekken | n.v.t. | Geen OAuth of OIDC (ADR 0006) |

## V11 Cryptografie

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V11.1.1 | Gedocumenteerd beleid voor sleutelbeheer, met levenscyclus | voldaan | P08: overzicht van geheimen, bewaren, vervangen (jaarlijks en direct bij een lek) en intrekken |
| V11.1.2 | Cryptografische inventaris: sleutels, algoritmen en certificaten, met waar ze gebruikt worden | voldaan | Overzicht van algoritmen, sleutels en certificaten met waar ze gebruikt worden: P08 "Cryptografie" (#154) |
| V11.2.1 | Bewezen implementaties van cryptografie | voldaan | argon2-cffi, `hashlib` en `secrets` van Python, Django, django-otp, age (ADR 0031) en TLS van Caddy |
| V11.2.2 | Algoritmen en instellingen zijn te vervangen (crypto-agility) | voldaan | Algoritme en instellingen voor wachtwoorden via `PASSWORD_HASHERS` (`accounts/hashers.py`); Django rekent een oude hash bij inloggen om |
| V11.2.3 | Minstens 128 bits veiligheid | voldaan | Links en apparaatcookie 256 bits, TOTP-sleutel 160 bits, SHA-256, TLS 1.2 en 1.3 |
| V11.3.1 | Geen onveilige blokmodus (ECB) of zwakke padding | voldaan | De app versleutelt zelf niets; back-ups met age (ChaCha20-Poly1305, ADR 0031), verkeer met TLS van Caddy |
| V11.3.2 | Alleen goedgekeurde versleuteling, zoals AES-GCM | voldaan | age gebruikt ChaCha20-Poly1305 (ADR 0031); TLS 1.2 en 1.3 (gemeten) |
| V11.3.3 | Versleutelde gegevens beschermd tegen wijziging | voldaan | age versleutelt geauthenticeerd (AEAD), ADR 0031 |
| V11.4.1 | Alleen goedgekeurde hashfuncties; geen MD5 voor beveiliging | voldaan | Voor beveiliging alleen SHA-256, HMAC-SHA256 en Argon2id; MD5 alleen als controlegetal voor de upload (`usedforsecurity=False`, `app/backup.py`); HMAC-SHA1 alleen in TOTP volgens RFC 6238. Toelichting in P08 "Cryptografie" (#154) |
| V11.4.2 | Wachtwoorden met een zware, goedgekeurde wachtwoordhash | voldaan | Argon2id met m=19 MiB, t=2, p=1 (minimum van OWASP, `accounts/hashers.py`): `app/accounts/tests/test_gebruiker.py::test_wachtwoord_met_argon2id` (SEC-AUT-02) |
| V11.4.3 | Botsingsbestendige hashes voor integriteit | voldaan | SHA-256 (`accounts/models.py`, `Gebruiker.get_session_auth_hash`) |
| V11.4.4 | Sleutels uit wachtwoorden afleiden met key stretching | n.v.t. | De app leidt geen sleutels af uit wachtwoorden |
| V11.5.1 | Niet te raden waarden uit een veilige bron, minstens 128 bits | voldaan | `secrets.token_urlsafe(32)` voor links (`accounts/models.py::Token`) en de apparaatcookie (`accounts/apparaat.py`); sessiesleutels van Django. UUID's in URL's zijn geen geheim: de toegang wordt apart gecontroleerd (SEC-TOE-02) |
| V11.6.1 | Goedgekeurde algoritmen voor sleutels en handtekeningen | n.v.t. | De app maakt zelf geen sleutelparen of handtekeningen; TLS-certificaten regelt Caddy, de back-upsleutel is van age (X25519) |

## V12 Veilige communicatie

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V12.1.1 | Alleen TLS 1.2 en 1.3, de nieuwste bij voorkeur | voldaan | Gemeten: TLS 1.2 en 1.3 werken. TLS 1.0 en 1.1 kon de lokale openssl niet aanbieden; het Caddy-blok (`deploy/caddy/test.hanumanchalisa.nl.caddy`) wijzigt de standaard van Caddy (minimaal 1.2) niet |
| V12.1.2 | Alleen aanbevolen cipher suites, de sterkste eerst | voldaan | Gemeten op test (8 december 2026, openssl): TLS 1.2 alleen ECDHE-ECDSA met AES-GCM of ChaCha20-Poly1305; TLS 1.3 de drie AEAD-suites. Geen CBC, RSA-sleuteluitwisseling of export-suites |
| V12.1.3 | mTLS-certificaten controleren vóór gebruik | n.v.t. | Geen mTLS |
| V12.2.1 | TLS voor alle verkeer met de buitenwereld, zonder terugval | voldaan | Gemeten: http geeft 308 naar https; HSTS (V3.4.1) |
| V12.2.2 | Publiek vertrouwde certificaten | voldaan | Let's Encrypt (gemeten; `docs/server.md`) |
| V12.3.1 | Versleuteld protocol voor alle in- en uitgaande verbindingen | bewust afwijkend | Naar buiten versleuteld: Mistral (https), Brevo (STARTTLS), Better Stack (`app/kern/tests/test_backup.py::test_heartbeat_alleen_over_https`), de opslag bij OVH (https) en SSH; de proxy `uit` laat TLS dicht (ADR 0038). Binnen de server zonder TLS: Caddy naar de app en de app naar de database. Dat loopt over afgesloten netwerken met alleen eigen containers en Caddy (`hanumanchalisa-web`, `intern`), niet meer over het netwerk van Forgejo en zijn runner (ADR 0038, akkoord van Loes 9 december 2026): `app/kern/tests/test_compose.py::test_alleen_de_proxy_komt_op_internet_en_alleen_naar_de_lijst` |
| V12.3.2 | TLS-clients controleren het certificaat van de server | voldaan | httpx controleert standaard (`gids/vraag.py`, `kennis/documenten.py`); de mail van Django gebruikt `ssl.create_default_context()`; curl in `app/backup.py` controleert standaard (SEC-EXT-01) |
| V12.3.3 | TLS tussen interne HTTP-diensten, zonder terugval | bewust afwijkend | Caddy praat over http met de app, op het afgesloten netwerk `hanumanchalisa-web` waar alleen Caddy en de apps van deze site op zitten (ADR 0038, akkoord van Loes 9 december 2026). TLS daarbinnen zou een certificaat in de gedeelde Caddy vragen. Rooktest op test 9 december 2026: de app zit alleen op `hanuman-test_intern` en `hanumanchalisa-web` |
| V12.3.4 | Interne TLS met vertrouwde certificaten | n.v.t. | Er is nu geen interne TLS (zie V12.3.3) |

## V13 Configuratie

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V13.1.1 | Alle communicatie met andere diensten gedocumenteerd | voldaan | E7 §4, §7 en §8, `docs/privacy/verwerkers.md`, `docs/server.md`; gebruikers geven geen externe adressen op |
| V13.2.1 | Verbindingen tussen backendonderdelen zijn geauthenticeerd | voldaan | Database met wachtwoord, Mistral met een sleutel, Brevo met een SMTP-login, de opslag bij OVH met een sleutel (P08) |
| V13.2.2 | Backendonderdelen draaien met minimale rechten | voldaan | De container draait zonder root, alleen-lezen en zonder capabilities: `app/kern/tests/test_compose.py::test_app_draait_niet_als_root_en_alleen_lezen`. App en back-up loggen in de database in als `hanuman_app`, eigenaar van de eigen tabellen en geen superuser (`deploy/db/app-gebruiker.sh`, ADR 0038): `app/kern/tests/test_compose.py::test_app_gebruikt_een_eigen_databasegebruiker`. Op test 9 december 2026: `usesuper` false, 0 van 38 tabellen van een ander, `COPY … PROGRAM` geweigerd. De back-upsleutel mag alleen toevoegen (SEC-DAT-05) |
| V13.2.3 | Geen standaardwachtwoorden voor diensten | voldaan | `POSTGRES_PASSWORD` is verplicht uit `.env` (`compose.yml`); elke omgeving heeft eigen geheimen (P08) |
| V13.2.4 | Allowlist van externe systemen waarmee de app praat | voldaan | Uitgaande adressen staan vast in de instellingen en `compose.yml` (Mistral, Brevo, OVH, Better Stack); invoer van gebruikers kiest nooit een bestemming |
| V13.2.5 | De server zelf beperkt waarheen hij verzoeken stuurt | voldaan | App, back-up en bewaking zitten alleen op afgesloten netwerken; de enige weg naar buiten is de proxy `uit`, die alleen naar Mistral, Brevo, Better Stack en de opslag bij OVH doorstuurt (`deploy/uit/nginx.conf`, ADR 0038): `app/kern/tests/test_compose.py::test_alleen_de_proxy_komt_op_internet_en_alleen_naar_de_lijst`. Op test 9 december 2026: rechtstreeks naar 1.1.1.1 en naar example.com geweigerd; Mistral, Brevo, back-up naar OVH en heartbeat gelukt |
| V13.3.1 | Geheimen beheerd met een kluis | bewust afwijkend | Geheimen in `.env` met rechten 600 (gemeten 9 december 2026), een kopie in Bitwarden, elke dienst alleen de eigen variabelen; geen kluisdienst: ADR 0039 (#154) |
| V13.3.2 | Toegang tot geheimen volgens minimale rechten | voldaan | `.env` met rechten 600 en eigenaar `hanuman`; mappen 750 (P08, `docs/server.md`) |
| V13.4.1 | Geen versiebeheergegevens (`.git`) bereikbaar | voldaan | `.dockerignore` sluit `.git` uit; het image krijgt alleen `app/`, `skill/` en `kennis/` (`Dockerfile`) |
| V13.4.2 | Debugstanden uit in productie | voldaan | `DEBUG = False` (`config/settings/prod.py`): `app/kern/tests/test_beveiliging.py::test_productie_alleen_https_met_lange_hsts` |
| V13.4.3 | Geen mapoverzichten | voldaan | Caddy werkt alleen als reverse proxy (`deploy/caddy/`); WhiteNoise toont geen mappen |
| V13.4.4 | HTTP TRACE niet ondersteund in productie | voldaan | TRACE geeft 405 op de app met productie-instellingen (lokaal, #54) en 401 op test (extra wachtwoord) |
| V13.4.5 | Documentatie- en bewakingseindpunten alleen open als dat bedoeld is | voldaan | `/gezond` is bedoeld en geeft alleen "ok" (E7 §6). `/voorbeeld` geeft op productie 404 (`VOORBEELD` in `config/settings/prod.py`, #152); op test blijft hij open voor Loes: `app/kern/tests/test_productie.py::test_geen_voorbeeldpagina_op_productie` |

## V14 Gegevensbescherming

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V14.1.1 | Gevoelige gegevens in kaart gebracht en ingedeeld naar beschermingsniveau | voldaan | `docs/privacy/verwerkingsregister.md` en `docs/privacy/dpia-toets.md`: per verwerking de gegevens, met reflecties en gidsvragen als bijzonder persoonsgegeven |
| V14.1.2 | Beschermingseisen per niveau gedocumenteerd | voldaan | Verwerkingsregister (ontvangers, bewaartermijn en maatregelen per verwerking), E4 §DAT en §LOG, ADR 0008 |
| V14.2.1 | Geen gevoelige gegevens in URL of querystring | voldaan | De sessie alleen in een cookie (SEC-SES-01). De eenmalige links per mail dragen een token in het pad: 256 bits, kort geldig, alleen als hash bewaard, en het logboek schrijft alleen het routepatroon: `app/kern/tests/test_logboek.py::test_onbekende_pagina_logt_route_en_kort_ip_maar_geen_link` |
| V14.2.2 | Geen gevoelige gegevens in caches van servercomponenten | voldaan | Caddy cachet niet; de cache van de app (een databasetabel) bevat alleen tellingen voor afremmen, met een vervaltijd van hooguit een uur (`accounts/afremmen.py`) |
| V14.2.3 | Geen gevoelige gegevens naar trackers of andere derden | voldaan | Geen externe bronnen (SEC-HDR-05): `app/kern/tests/test_browser.py::test_alles_komt_van_de_eigen_site`; geen persoonsgegevens naar Mistral: `app/gids/tests/test_gids.py::test_geen_persoonsgegevens_naar_mistral` |
| V14.2.4 | Maatregelen per beschermingsniveau ook ingevoerd | open | Grotendeels ingevoerd (toegang, bewaartermijnen, logregels, versleutelde back-ups). De schijf van de server is niet versleuteld (SEC-DAT-03). Loes koos op 9 december 2026 voor versleutelen; dat vraagt een nieuwe installatie van de hele server en is issue #158 |
| V14.3.1 | Gegevens na het einde van de sessie uit de browser gewist | voldaan | Uitloggen stuurt `Clear-Site-Data: "cache", "storage"` (`app/accounts/tests/test_inloggen.py::test_inloggen_en_uitloggen`); niets in localStorage (HTMX-geschiedenis uit); ingelogde pagina's met `no-store` (V14.3.2) |
| V14.3.2 | `Cache-Control: no-store` voor gevoelige gegevens | voldaan | Elke pagina voor een ingelogde gebruiker krijgt `no-store` (`accounts/middleware.py::sessieduur`): `app/accounts/tests/test_account.py::test_ingelogde_pagina_komt_niet_in_de_browsercache`; gemeten op test |
| V14.3.3 | Geen gevoelige gegevens in browseropslag | voldaan | Geen eigen JavaScript en geen localStorage; cookies bevatten alleen willekeurige kenmerken (sessie, CSRF, apparaat) |

## V15 Veilig programmeren en architectuur

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V15.1.1 | Termijnen naar risico voor het bijwerken van kwetsbare bibliotheken | voldaan | Termijnen naar ernst (kritiek 3 dagen, hoog 14, middel 45, laag 90): P13 "Termijnen voor lekken", SEC-KET-05 (#154) |
| V15.1.2 | Inventaris (SBOM) van bibliotheken uit vertrouwde bronnen | voldaan | `requirements.txt` met versies en hashes, geïnstalleerd met `--require-hashes` (`Dockerfile`); images met een vaste versie: `app/kern/tests/test_compose.py::test_basisimages_hebben_een_vaste_versie` (SEC-KET-01, SEC-KET-03) |
| V15.1.3 | Documentatie noemt zware of tijdrovende functies en hoe overbelasting te voorkomen | voldaan | Gids en kennisbank (ADR 0025, E7 §8, SEC-GDS-01); geheugen van Argon2 (`accounts/hashers.py`, E7 §1) |
| V15.2.1 | Geen onderdelen die hun hersteltermijn voorbij zijn | voldaan | Elke bouw haalt de beveiligingsupdates van Debian binnen (`Dockerfile`, #154); gemeten 9 december 2026: 0 openstaande updates in het image (vóór #154 waren het er 8, o.a. libc en openssl). pip-audit in `make check` voor de Python-bibliotheken; maandelijkse controle in P13 |
| V15.2.2 | Verdediging tegen overbelasting van zware functies | voldaan | Daglimieten van de gids (V2.3.2); snelheidslimiet: `app/kern/tests/test_snelheidslimiet.py::test_boven_de_limiet_volgt_429`; geheugengrens per container: `app/kern/tests/test_compose.py::test_elke_dienst_herstart_heeft_geheugengrens_en_gezondheidscheck` |
| V15.2.3 | Productie bevat alleen wat nodig is (geen testcode of voorbeelden) | voldaan | `.dockerignore` sluit `app/*/tests` uit van het image en `/voorbeeld` is uit op productie (#152): `app/kern/tests/test_productie.py::test_geen_voorbeeldpagina_op_productie`; image op test nagekeken in het testverslag van #152 |
| V15.3.1 | Alleen de nodige velden teruggeven | voldaan | Geen API; templates tonen gekozen velden; de download bevat alleen eigen gegevens: `app/privacy/tests/test_privacy.py::test_download_bevat_alles_van_mij_en_niets_van_een_ander` |
| V15.3.2 | Externe aanroepen volgen geen doorverwijzingen, tenzij bedoeld | voldaan | httpx volgt standaard geen doorverwijzingen (`gids/vraag.py`, `kennis/documenten.py`); curl in `app/backup.py` zonder `-L` |
| V15.3.3 | Bescherming tegen mass assignment | voldaan | Formulieren met vaste velden, geen ModelForm voor gebruikers; de rol is niet bewerkbaar: `app/accounts/tests/test_aanmelden.py::test_rol_meesturen_maakt_geen_leraar`, `app/accounts/tests/test_gebruiker.py::test_geen_verzoek_kan_de_rol_wijzigen` |
| V15.3.4 | Het echte IP-adres van de gebruiker betrouwbaar doorgeven | open | Over IPv4 goed: `app/kern/tests/test_snelheidslimiet.py::test_limiet_geldt_per_ip_adres_van_caddy`, `app/kern/tests/test_snelheidslimiet.py::test_vervalst_eerste_adres_helpt_niet`. Over IPv6 ziet de app een intern Docker-adres (`docs/server.md`, #17): alle IPv6-bezoekers delen één snelheidslimiet en het logboek ziet hun adres niet |
| V15.3.5 | Strikte typen en vergelijkingen (geen type juggling) | voldaan | Python met typecontrole (mypy, P03); formulieren zetten invoer om naar het juiste type; het extra wachtwoord vergeleken met `hmac.compare_digest` (`kern/middleware.py`) |
| V15.3.6 | JavaScript zonder prototype pollution | n.v.t. | Geen eigen JavaScript; alleen HTMX, zelf gehost (SEC-KET-01) |
| V15.3.7 | Bescherming tegen HTTP parameter pollution | voldaan | Django houdt querystring (`request.GET`) en formulier (`request.POST`) gescheiden; formulieren lezen alleen POST; `next` wordt in beide gevallen gecontroleerd (`accounts/views.py::_verder`) |

## V16 Logging en foutafhandeling

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V16.1.1 | Inventaris van de logging per laag (wat, formaat, plek, toegang, bewaartermijn) | voldaan | Logging per laag (app, beveiligingslog, PostgreSQL, proxy, Caddy, systemd-journaal, server): wat, formaat, plek, toegang en bewaartermijn in E7 §9, gemeten op de server (#154). Docker-logs begrensd in `compose.yml`: `app/kern/tests/test_compose.py::test_docker_logs_van_elke_blijvende_dienst_begrensd` |
| V16.2.1 | Elke logregel zegt wanneer, waar, wie en wat | voldaan | `kern/logboek.py::JsonOpmaak` (tijd, module, verzoeknummer, gebruiker, kort IP-adres) en `kern.Beveiligingslog`: `app/kern/tests/test_beveiligingslog.py::test_inloggen_gelukt_met_kort_ip` |
| V16.2.2 | Gesynchroniseerde klokken; tijden in UTC of met tijdzone | voldaan | Logtijden in UTC (`kern/logboek.py`, `USE_TZ = True`). De server synchroniseert met chrony (`docs/server.md`); de bewaking meldt elk uur een storing als de server niet gesynchroniseerd is (`deploy/systemd/hanuman-bewaking@.service`, #153): `app/kern/tests/test_bewaking.py::test_klok_niet_gesynchroniseerd_of_onbekend_meldt_storing` |
| V16.2.3 | Logs alleen naar gedocumenteerde plekken | voldaan | stdout, `app.jsonl` en `kern.Beveiligingslog` (E7 §9, `config/settings/base.py`); geen toegangslog van Gunicorn (`Dockerfile`) |
| V16.2.4 | Een gangbaar logformaat dat de verwerker kan lezen | voldaan | JSON, één regel per gebeurtenis (E7 §9, `kern/logboek.py`) |
| V16.2.5 | Gevoelige gegevens alleen loggen zoals het beschermingsniveau toestaat | voldaan | `app/kern/tests/test_beveiligingslog.py::test_geen_wachtwoord_e_mailadres_link_of_volledig_ip_in_het_log`, `app/kern/tests/test_logboek.py::test_fout_toont_geen_details_en_logt_soort_zonder_invoer` (SEC-LOG-02) |
| V16.3.1 | Elke inlogpoging gelogd, gelukt en mislukt | voldaan | `app/kern/tests/test_beveiligingslog.py::test_inloggen_gelukt_met_kort_ip`, `app/kern/tests/test_beveiligingslog.py::test_inloggen_mislukt_met_account_en_bij_onbekend_adres_zonder`, `app/kern/tests/test_beveiligingslog.py::test_tweestap_aan_foute_code_en_uit` |
| V16.3.2 | Geweigerde toegang gelogd | voldaan | `app/kern/tests/test_beveiligingslog.py::test_toegang_geweigerd_op_een_leraarspagina_alleen_voor_wie_ingelogd_is`, `app/kern/tests/test_beveiligingslog.py::test_toegang_geweigerd_voor_het_object_van_een_ander`, `app/kern/tests/test_beveiligingslog.py::test_toegang_geweigerd_op_het_beheerscherm_voor_iedereen_behalve_de_leraar` |
| V16.3.3 | Gedocumenteerde gebeurtenissen én pogingen om controles te omzeilen gelogd | voldaan | De gebeurtenissen van SEC-LOG-01 staan in het beveiligingslog (`docs/eisen/dekking.md`). Ook een ingevuld lokveld, de aanmeldlimiet en de snelheidslimiet (één regel per minuut per adres) komen erin (#152): `app/accounts/tests/test_aanmelden.py::test_ingevuld_lokveld_geeft_geen_account_maar_wel_een_nette_pagina`, `app/accounts/tests/test_aanmelden.py::test_zesde_aanmelding_per_ip_binnen_het_uur_geweigerd`, `app/kern/tests/test_snelheidslimiet.py::test_eerste_verzoek_boven_de_limiet_in_het_beveiligingslog` |
| V16.3.4 | Onverwachte fouten en falende beveiliging (zoals TLS naar de backend) gelogd | voldaan | `app/kern/tests/test_logboek.py::test_fout_toont_geen_details_en_logt_soort_zonder_invoer`; Mistral onbereikbaar als waarschuwing (`gids/vraag.py`); mail: `app/meldingen/tests/test_mail.py::test_na_vijf_pogingen_opgegeven_met_fout_in_het_logboek` |
| V16.4.1 | Logs gecodeerd tegen log-injectie | voldaan | Elke regel via `json.dumps` (`kern/logboek.py`), dus regeleinden en aanhalingstekens geëscapet; het beveiligingslog is een databasetabel |
| V16.4.2 | Logs beschermd tegen inzage en wijziging | voldaan | Logmap met rechten 700 (`docs/server.md`); beveiligingslog alleen-lezen in het beheerscherm: `app/kern/tests/test_beveiligingslog.py::test_beheerscherm_toont_het_log_alleen_lezen`. Wie de server overneemt, kan de lokale logs wijzigen, maar niet de kopieën: het beveiligingslog zit in de dagelijkse dump, en het logboek van gisteren gaat elke nacht versleuteld naar de opslag met Object Lock (30 dagen): `app/kern/tests/test_backup.py::test_logboek_van_gisteren_gaat_versleuteld_naar_de_opslag` (#155) |
| V16.4.3 | Logs naar een apart systeem voor analyse en alarmering | bewust afwijkend | Opslag apart: elke nacht een versleutelde kopie naar de OVH-opslag (SEC-LOG-05). Alarmering: de bewaking meldt fouten uit het logboek bij Better Stack (ADR 0032). Geen aparte logdienst voor analyse: een nieuwe verwerker en kosten wegen niet op tegen de omvang van de app (voorstel in #155; Loes beslist bij haar akkoord op de pull request) |
| V16.5.1 | Algemene foutmelding, zonder technische details | voldaan | `app/kern/tests/test_logboek.py::test_fout_toont_geen_details_en_logt_soort_zonder_invoer`, `app/kern/tests/test_logboek.py::test_onbekende_pagina_toont_eigen_foutpagina` (SEC-LOG-04) |
| V16.5.2 | Veilig blijven werken als een externe dienst uitvalt | voldaan | `app/gids/tests/test_gids.py::test_mistral_onbereikbaar_nette_melding_en_niets_geteld`, `app/meldingen/tests/test_mail.py::test_onbereikbare_mailserver_later_alsnog_verstuurd` |
| V16.5.3 | Bij een fout veilig dicht, niet open | voldaan | `app/gids/tests/test_moderatie.py::test_moderatie_onbereikbaar_geen_hoofdmodel_en_niets_bewaard` (SEC-GDS-02), `app/kern/tests/test_rechten.py::test_middleware_weigert_een_view_zonder_regel` |

## V17 WebRTC

| Eis | Wat het vraagt (kort, eigen woorden) | Status | Bewijs of reden |
| --- | --- | --- | --- |
| V17.1.1 | TURN-server geeft geen toegang tot interne of speciale adressen | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.2.1 | DTLS-sleutel beheerd volgens het sleutelbeleid | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.2.2 | Mediaserver met goedgekeurde DTLS-suites | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.2.3 | SRTP-authenticatie gecontroleerd op de mediaserver | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.2.4 | Mediaserver blijft werken bij misvormde SRTP-pakketten | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.3.1 | Signaleringsserver blijft werken bij een vloed van berichten | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
| V17.3.2 | Signaleringsserver blijft werken bij misvormde berichten | n.v.t. | Geen WebRTC (geen spraak, video of TURN-server) |
