"""Kaufteile mit Preis (brutto, 19 % MwSt.) und Quelle, Stand 01.12.2026. Nicht im Warenkorb geprüft.

Motedis-Preise: Shopseiten und Preisliste https://www.motedis.com/de/aluminium-profile-prices (netto, hier mal 1,19).
Kaufrollen: Torwegge (Stahl-Tragrolle Ø50), Kantholz: Hornbach. Elektronik: aus docs/reports/Scanaufbau mit vier
Kameras.md (Status dort übernommen).
"""

from __future__ import annotations

from .auslegung import Teil, brutto

MOTEDIS = "Motedis"
U_MOT = "https://www.motedis.com/de/"


def profil_40x40(laenge_mm: float, menge: int = 1, gruppe: str = "") -> Teil:
    """Zuschnitt 40x40 leicht I-Typ Nut 8, Meterpreis „Cut to size“ 15,92 netto. Menge in Metern."""
    return Teil("Aluprofil 40x40 leicht I-Typ Nut 8, Zuschnitt", round(menge * laenge_mm / 1000, 3), "m",
                brutto(15.92), MOTEDIS, "40x40L I-Typ Nut 8", U_MOT + "Aluprofil-40x40L-I-Typ-Nut-8", "belegt",
                gruppe, laengen=[laenge_mm] * menge)


def winkel_40(menge: int, gruppe: str = "") -> list[Teil]:
    """Winkel 40 mit Befestigung: je Winkel 2 Nutensteine M8 und 2 Zylinderschrauben M8x16."""
    return [
        Teil("Winkel 40 I-Typ Nut 8", menge, "Stk", brutto(0.79), MOTEDIS, "S8IBR40", U_MOT + "Winkel-40-I-Typ-Nut-8",
             "belegt", gruppe),
        *befestigung(2 * menge, gruppe),
    ]


def befestigung(menge: int, gruppe: str = "", schraube: str = "M8x16") -> list[Teil]:
    """Nutenstein mit Steg M8 und Zylinderschraube DIN 912."""
    preis = {"M8x16": 0.13, "M8x20": 0.14, "M8x30": 0.17}[schraube]
    return [
        Teil("Nutenstein mit Steg I-Typ Nut 8 M8", menge, "Stk", brutto(0.19), MOTEDIS, "S8ISMONM8",
             U_MOT + "Nutenstein-mit-Steg-I-Typ-Nut-8-M8", "belegt", gruppe),
        Teil(f"Zylinderschraube DIN 912 {schraube}", menge, "Stk", brutto(preis), MOTEDIS, f"DIN 912 {schraube}",
             U_MOT + "Zylinderschraube-mit-Innensechskant-nach-DIN-912/" + schraube,
             "belegt" if schraube == "M8x16" else "schaetzung", gruppe,
             "ab-Preis" if schraube == "M8x16" else "Preis wie M8x16 geschätzt"),
    ]


def endkappe(menge: int, gruppe: str = "") -> Teil:
    return Teil("Abdeckkappe 40x40 Nut 8", menge, "Stk", 0.40, MOTEDIS, "", "", "schaetzung", gruppe)


def stellfuss(menge: int, gruppe: str = "") -> Teil:
    return Teil("Stellfuß M8 Stahl", menge, "Stk", brutto(5.89), MOTEDIS, "", U_MOT + "Stellfuesse-M8-Stahl",
                "belegt", gruppe, "Variante (Teller-Ø, Gewindelänge) im Shop wählen")


TORWEGGE = "Torwegge"
_ROLLE = {  # Einbaulänge: (Art.-Nr., URL, Staffel brutto {ab Stück: Preis}), Shopseite 01.12.2026
    300: ("0022777", "https://torwegge.shop/Standard-Tragrolle-Stahl-verzinkt-OE-50mm-EL-300mm/0022777",
          {1: 15.21, 2: 14.45, 4: 13.69, 6: 12.92, 110: 10.65}),
    200: ("0022776", "https://torwegge.shop/Standard-Tragrolle-Stahl-verzinkt-OE-50mm-EL-200mm/0022776",
          {1: 13.54, 2: 12.86, 4: 12.19, 6: 11.51, 110: 9.48}),
}


def rollen_name(el: int) -> str:
    return f"Tragrolle Stahl verzinkt Ø50x1,5, EL {el}, Innengewinde M8"


def tragrolle(el: int, menge: int, gruppe: str = "") -> Teil:
    """Stahl-Tragrolle Ø50, Konuskugellager, 160 kg je Rolle, Achse Ø12 mit Innengewinde M8 (Torwegge).
    Preis nach Staffel für `menge`; bauen.py setzt die Gesamtmenge der Bestellung ein (tragrollen_staffeln)."""
    artnr, url, staffel = _ROLLE[el]
    preis = staffel[max(ab for ab in staffel if ab <= max(menge, 1))]
    return Teil(rollen_name(el), menge, "Stk", preis, TORWEGGE, artnr, url, "belegt", gruppe,
                "Tragkraft 160 kg, Staffelpreis nach Gesamtmenge")


def tragrollen_staffeln(teile: list[Teil], bestellung: list[Teil] | None = None) -> list[Teil]:
    """Preise der Tragrollen nach der Gesamtmenge je Einbaulänge in der Bestellung (Standard: teile), Eingabe
    unverändert."""
    bestellung = teile if bestellung is None else bestellung
    menge = {el: sum(t.menge for t in bestellung if t.name == rollen_name(el)) for el in _ROLLE}
    aus = []
    for t in teile:
        for el in _ROLLE:
            if t.name == rollen_name(el):
                t = Teil(**{**t.__dict__, "preis": tragrolle(el, int(menge[el])).preis, "laengen": list(t.laengen)})
        aus.append(t)
    return aus


def versand_torwegge(gewicht_kg: float) -> Teil:
    """Versand Torwegge nach Gewicht (Versandseite 01.12.2026, brutto): bis 15 kg 6,90, bis 30 kg 9,40,
    bis 50 kg 18,45."""
    for grenze, preis in ((15, 6.90), (30, 9.40), (50, 18.45)):
        if gewicht_kg <= grenze:
            return Teil("Versand Torwegge (nach Gewicht)", 1, "Stk", preis, TORWEGGE, "",
                        "https://torwegge.shop/widgets/cms/b15f3de6cf2c4e91a23bb22000286d86", "belegt", "Versand",
                        f"{gewicht_kg:.1f} kg")
    raise ValueError("über 50 kg: Versand Torwegge anfragen")


ROLLE_GEWICHT_KG = {300: 0.9, 200: 0.6}  # Versandgewicht je Rolle (EL 300: rollenmarkt.de, EL 200: Torwegge)

HORNBACH = "Hornbach"
KANTHOLZ = "Kantholz Fichte 60x60, Zuschnitt aus Stange 2000"


def kantholz(laenge_mm: float, menge: int = 1, gruppe: str = "") -> Teil:
    """Zuschnitt aus Kantholz Fichte 60 x 60 x 2000 (Hornbach), selbst ablängen. Preis über die Stangen."""
    return Teil(KANTHOLZ, round(menge * laenge_mm / 1000, 3), "m", 0.0, HORNBACH, "3303922",
                "https://www.hornbach.de/p/konsta-kantholz-fichte-2000-x-60-x-60-mm/3303922/", "belegt", gruppe,
                "Preis über Stangen", laengen=[laenge_mm] * menge)


def stangen_kantholz(anzahl: int) -> Teil:
    return Teil("Kantholz Fichte 60 x 60 x 2000 mm (Konsta)", anzahl, "Stk", 6.70, HORNBACH, "3303922",
                "https://www.hornbach.de/p/konsta-kantholz-fichte-2000-x-60-x-60-mm/3303922/", "belegt", "Holz",
                "Abholung im Markt, Preis je Stück brutto")


def rollenschraube(menge: int, gruppe: str = "", laenge: int = 50) -> Teil:
    """M8 durch Profil (40) oder Kantholz (60) in das Innengewinde der Rollenachse, mit Scheibe."""
    return Teil(f"Sechskantschraube DIN 933 M8x{laenge} mit Scheibe", menge, "Stk", 0.35, "", "", "",
                "schaetzung", gruppe, "Rollenachse, Einschraubtiefe vor dem Kauf an der Rolle messen")


def holzschraube(menge: int, gruppe: str = "") -> Teil:
    return Teil("Holzschraube 6x100 Teilgewinde", menge, "Stk", 0.15, "", "", "", "schaetzung", gruppe)


def einschlagmutter(menge: int, gruppe: str = "") -> Teil:
    return Teil("Einschlagmutter M8 (Stellfuß im Kantholz)", menge, "Stk", 0.25, "", "", "", "schaetzung", gruppe)


def stirnverschraubung(menge: int, gruppe: str = "") -> list[Teil]:
    """Ecke ohne Winkel: Bohrung Ø8,5 quer durch das durchgehende Profil, M8 in die Kernbohrung des stoßenden
    Profils geschnitten, Zylinderschraube M8x60 (Kopf in der Nut versenkt bzw. außen)."""
    return [Teil("Zylinderschraube DIN 912 M8x60", menge, "Stk", 0.40, MOTEDIS, "DIN 912 M8x60", "", "schaetzung",
                 gruppe, "Stirnverschraubung, Preis geschätzt")]


def knotenblech(menge: int, gruppe: str = "", an_profil: bool = True) -> list[Teil]:
    """Knotenblech Multiplex 18 aus Restholz. Am Alu-Holm 2 x M8x30 mit Nutenstein, am Kantholz Holzschrauben."""
    teile = [Teil("Knotenblech Multiplex Birke 18 mm (Restholz)", menge, "Stk", 0.0, "Werkstatt", "", "",
                  "vorhanden", gruppe, "Form nach Zeichnung")]
    if an_profil:
        return teile + befestigung(2 * menge, gruppe, "M8x30") + [holzschraube(3 * menge, gruppe)]
    return teile + [holzschraube(6 * menge, gruppe)]


def stellschraube(menge: int, gruppe: str = "") -> Teil:
    """Höheneinstellung der Bahnböcke statt Stellfuß: Sechskantschraube M8x60 mit Kontermutter in einer
    Einschlagmutter (die zählt stuetze), Kopf auf dem Boden."""
    return Teil("Sechskantschraube DIN 933 M8x60 mit Kontermutter (Stellschraube)", menge, "Stk", 0.40, "", "", "",
                "schaetzung", gruppe)


def druckteile() -> Teil:
    return Teil("PETG-Filament 1 kg (alle Druckteile)", 1, "Stk", 20.0, "", "", "", "schaetzung", "Druckteile")


def lichtabschluss(variante: str) -> list[Teil]:
    if variante == "box":
        return [Teil("Stoffhülle der LED-Box (vorhanden, zerlegt)", 1, "Stk", 0.0, "", "", "", "vorhanden",
                     "Lichtabschluss", "über Station gespannt, mit Klett"),
                Teil("Klettband selbstklebend 2 m", 1, "Stk", 6.0, "", "", "", "schaetzung", "Lichtabschluss")]
    return [Teil("Bühnenmolton schwarz 300 g/m², 3 m x 1,5 m", 3, "m", 10.0, "", "", "", "schaetzung",
                 "Lichtabschluss", "Hülle mit Schlitzen für Ein-/Auslauf"),
            Teil("Klettband selbstklebend 5 m", 1, "Stk", 9.0, "", "", "", "schaetzung", "Lichtabschluss")]


def elektronik() -> list[Teil]:
    """Elektronik, Licht, Laser, Messrad, Kalibrierung: wie im Bericht Scanaufbau (01.12.2026), Status übernommen."""
    g = "Elektronik"
    b = "Bericht Scanaufbau 01.12.2026"
    return [
        Teil("Raspberry Pi Camera Module 3 (66°)", 4, "Stk", 28.90, "BerryBase", "", "https://www.berrybase.de/en/"
             "raspberry-pi-camera-module-3-12mp", "belegt", g, "im Abruf nicht lieferbar"),
        Teil("Raspberry Pi 5, 1 GB", 2, "Stk", 50.0, "", "", "", "schaetzung", g, b),
        Teil("USB-C-Netzteil 27 W", 2, "Stk", 12.0, "", "", "", "schaetzung", g),
        Teil("microSD 32 GB", 2, "Stk", 7.0, "", "", "", "schaetzung", g),
        Teil("Kamerakabel Pi 5, 500 mm", 4, "Stk", 2.5, "", "", "", "schaetzung", g),
        Teil("Switch 5 Port + 3 Patchkabel", 1, "Stk", 18.0, "", "", "", "schaetzung", g),
        Teil("LED-Streifen LumiFlex1095 24 V 5000 K CRI95, 5 m", 1, "Stk", 39.90, "lumistrips", "",
             "https://www.lumistrips.com/catalog/product/view/id/29706/s/"
             "lumiflex1095-seoul-led-strip-cold-white-5000k-cri95-5m/", "belegt", g),
        Teil("Alu-Profil mit opalem Diffusor 1 m, 10er-Pack", 1, "Stk", 18.98, "eBay", "",
             "https://www.ebay.de/itm/286185329801", "belegt", g),
        Teil("Logic-Level-MOSFET-Module (10 Kanäle)", 1, "Stk", 8.0, "", "", "", "schaetzung", g),
        Teil("Netzteil 24 V 100 W", 1, "Stk", 22.0, "", "", "", "schaetzung", g),
        Teil("Kabel, Klemmen, Stecker", 1, "Stk", 15.0, "", "", "", "schaetzung", g),
        Teil("Linienlaser 650 nm Klasse 1 (Laserfuchs)", 2, "Stk", 38.90, "Voelkner", "",
             "https://www.voelkner.de/products/8476057/Laserfuchs-Linienlaser.html", "belegt", g,
             "Fächer mindestens 70° nötig, Fächerwinkel vor Kauf prüfen"),
        Teil("Raspberry Pi Pico", 1, "Stk", 5.0, "", "", "", "schaetzung", g),
        Teil("Inkrementalgeber 600 Imp./U", 1, "Stk", 18.0, "", "", "", "schaetzung", g),
        Teil("Zugfedern, O-Ringe, Kleinteile Messrad", 1, "Stk", 6.0, "", "", "", "schaetzung", g),
        Teil("Polycarbonat 3 mm 300 x 200 (Schutzscheibe Unterkamera)", 1, "Stk", 5.0, "", "", "", "schaetzung", g),
        Teil("Alu-Verbund 3 mm 300 x 245 (ChArUco-Tafeln)", 2, "Stk", 2.25, "eBay", "",
             "https://www.ebay.de/b/Dibond-3mm/141296/bn_7005334638", "belegt", g),
        Teil("Druck ChArUco, Sprühkleber, Etiketten", 1, "Stk", 10.0, "", "", "", "schaetzung", g),
    ]


# ---------------------------------------------------------------- Gleitleisten (Henri 02.12.2026)

KUNSTSTOFF = "Kunststoffhandel (Zuschnitt)"
GLEIT_PREIS_M = {"PTFE": 28.0, "PE-UHMW": 7.0}  # EUR brutto je m, 40 x 10, geschätzt: kein Shoppreis gefunden


def gleitleiste_name(werkstoff: str) -> str:
    return f"Gleitleiste {werkstoff} 40 x 10, Zuschnitt"


def gleitleiste(werkstoff: str, laenge_mm: float, menge: int = 1, gruppe: str = "") -> Teil:
    """Flachstab 40 x 10 als Gleitleiste, Senkbohrungen alle 150 mm. PTFE: kleinste Reibung, weich (Kriechen,
    Abrieb). PE-UHMW (PE 1000): Standard für Gleitleisten in Förderern, abriebfester, billiger, etwas mehr Reibung.
    Preise geschätzt (02.12.2026 kein Meterpreis für 40 x 10 gefunden), Angebot einholen."""
    return Teil(gleitleiste_name(werkstoff), round(menge * laenge_mm / 1000, 3), "m", GLEIT_PREIS_M[werkstoff],
                KUNSTSTOFF, "", "", "schaetzung", gruppe, "Meterpreis geschätzt, Angebot einholen",
                laengen=[laenge_mm] * menge)


def gleit_schraube(menge: int, gruppe: str = "", an_profil: bool = True) -> list[Teil]:
    """Befestigung der Leiste alle 150 mm, Kopf 2 mm versenkt: am Alu Senkschraube M6x20 DIN 7991 mit Nutenstein
    M6, am Kantholz Senkkopf-Holzschraube 4x40."""
    if an_profil:
        return [Teil("Senkschraube DIN 7991 M6x20", menge, "Stk", 0.15, MOTEDIS, "DIN 7991 M6x20", "", "schaetzung",
                     gruppe, "Preis geschätzt"),
                Teil("Nutenstein mit Steg I-Typ Nut 8 M6", menge, "Stk", brutto(0.19), MOTEDIS, "S8ISMONM6",
                     U_MOT + "Nutenstein-mit-Steg-I-Typ-Nut-8-M6", "schaetzung", gruppe, "Preis wie M8")]
    return [Teil("Senkkopf-Holzschraube 4x40", menge, "Stk", 0.05, "", "", "", "schaetzung", gruppe)]


def versand_kunststoff() -> Teil:
    return Teil("Versand Kunststoffhandel (Überlänge 2 m)", 1, "Stk", 15.0, KUNSTSTOFF, "", "", "schaetzung",
                "Versand", "geschätzt")
