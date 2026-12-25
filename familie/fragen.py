"""Fragen, mit denen das Handbuch gefüllt wird: eine nach der anderen, jederzeit unterbrechbar.

/fragen stellt die nächste offene Frage in der Gruppe. Wer antwortet, bekommt gleich die nächste. „später“ hört auf.
Das Sonntagsbriefing hängt höchstens eine offene Frage an. Stand im Handbuch unter "fragen":
{"<schluessel>": "beantwortet" | "egal"}. Neue Fragen einfach ergänzen, Schlüssel nie wiederverwenden.
"""

import re

# (Schlüssel, Bereich, Frage). Wichtiges zuerst: Schon mit den ersten sechs Antworten wird das Briefing brauchbar.
FRAGEN = (
    ("kind_alter", "kind", "Wie heißt eure Tochter, und wann hat sie Geburtstag?"),
    ("betreuung", "betreuung", "Geht sie in Kita, Schule oder zu Tageseltern? Wie heißt die Einrichtung?"),
    ("betreuung_zeiten", "betreuung", "Wann ist sie dort? Bitte je Wochentag, mit Bringen und Abholen."),
    ("bringen", "zustaendig", "Wer bringt sie an welchen Tagen, wer holt sie ab?"),
    ("arbeitszeiten", "rhythmus", "Wann seid ihr beide in einer normalen Woche fest weg?"),
    ("notfall", "betreuung", "Wer kann einspringen, wenn sie krank ist oder die Betreuung ausfällt?"),
    ("post", "zustaendig", "Wer kümmert sich um Post und Behörden?"),
    ("kita_kontakt", "zustaendig", "Wer hält den Kontakt zu Kita oder Schule?"),
    ("arzt_kind", "gesundheit", "Wie heißt ihr Kinderarzt oder ihre Kinderärztin?"),
    ("vorsorge", "gesundheit", "Welche Untersuchung oder Impfung steht bei ihr als Nächstes an?"),
    ("allergien", "gesundheit", "Gibt es Allergien oder Medikamente, die ich kennen soll?"),
    ("arzt_termine", "zustaendig", "Wer macht die Arzttermine für sie?"),
    ("krankenkasse", "vertraege", "Wo seid ihr drei krankenversichert?"),
    ("kindergeld", "behoerden", "Wer bekommt das Kindergeld?"),
    ("antraege", "behoerden", "Welche Anträge laufen gerade bei Ämtern?"),
    ("steuer", "geld", "Wer macht die Steuer, und bis wann soll sie fertig sein?"),
    ("vertraege", "vertraege", "Welche Verträge wollt ihr im Blick behalten? Zum Beispiel Strom, Internet, Handy."),
    ("miete", "wohnen", "Wohnt ihr zur Miete? Wie heißt die Hausverwaltung?"),
    ("aktivitaeten", "rhythmus", "Welche festen Termine hat eure Tochter außerdem? Zum Beispiel Turnen oder Musik."),
    ("geburtstage", "personen", "Welche Geburtstage in Familie und Freundeskreis darf ich nicht vergessen?"),
    ("einkauf", "zustaendig", "Wer kauft ein, wer plant das Essen?"),
    ("nerven", "sonstiges", "Was nervt euch an der Organisation gerade am meisten?"),
)
NACH_SCHLUESSEL = {k: (bereich, frage) for k, bereich, frage in FRAGEN}
SPAETER = re.compile(r"^\W*(später|spaeter|stopp?|pause|nicht jetzt|genug|morgen)\W*$", re.IGNORECASE)
EGAL = re.compile(r"^\W*(egal|überspringen|ueberspringen|weiter|nächste|naechste|passt nicht|keine?)\W*$", re.IGNORECASE)


def naechste(stand: dict) -> tuple[str, str] | None:
    """(Schlüssel, Frage) der ersten offenen Frage, None, wenn alle durch sind."""
    return next(((k, frage) for k, _, frage in FRAGEN if k not in stand), None)


def offen(stand: dict) -> int:
    return sum(k not in stand for k in NACH_SCHLUESSEL)


def ist_spaeter(text: str) -> bool:
    return bool(SPAETER.match(text or ""))


def ist_egal(text: str) -> bool:
    return bool(EGAL.match(text or ""))
