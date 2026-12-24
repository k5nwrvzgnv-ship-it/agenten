"""Vergleich vorher/nachher (docs/selbstpflege-plan.md E). Nur Zahlen, keine Inhalte.

python3 shared/pflege/vergleich.py            zeigt heute neben der Basis vom 24.12.2026 (gedacht für den 23.01.2027)
python3 shared/pflege/vergleich.py --basis    schreibt die Basis neu (nur einmal gedacht)
"""

import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import auftraege, config, freigabe, verbrauch  # noqa: E402

BASIS = HIER / "basis.json"
TAGE = 30
INSTANZEN = (config.KONTINGENT_DIR, config.KONTINGENT_DIR.parent / "lia" / "instanz")


def _seit(eintraege, feld: str, beginn: float) -> list[dict]:
    return [e for e in eintraege if e.get(feld) and datetime.fromisoformat(e[feld]).timestamp() >= beginn]


def korrekturfrei(entwuerfe: list[dict]) -> tuple[int, int]:
    """(ohne Korrektur freigegeben, entschiedene Ketten). Eine Kette ist ein Entwurf mit all seinen Folgefassungen."""
    vorgaenger = {e["vorgaenger"] for e in entwuerfe if e.get("vorgaenger")}
    enden = [e for e in entwuerfe if e["id"] not in vorgaenger and e["status"] in ("freigegeben", "abgelehnt")]
    return sum(e["status"] == "freigegeben" and not e.get("vorgaenger") for e in enden), len(enden)


def messen(jetzt: float | None = None) -> dict:
    jetzt = jetzt or time.time()
    beginn = jetzt - TAGE * 86400
    speicher = {z.split(":")[0]: int(z.split()[1]) // 1024 for z in Path("/proc/meminfo").read_text().splitlines()}
    laeufe = [e for e in verbrauch._eintraege() if e.get("zeit", 0) >= beginn]
    erledigt = [a for i in INSTANZEN for a in _seit(auftraege.erledigte(basis=i / "auftraege"), "erstellt", beginn)
                if a["status"] == "erledigt"]
    mails = [e for i in INSTANZEN for e in _seit(freigabe.erledigte(basis=i / "freigabe"), "erstellt", beginn)
             if e["typ"] == "mail"]
    kosten = verbrauch.kosten_je({a["id"] for a in erledigt})
    frei, alle = korrekturfrei(mails)
    return {
        "zeit": datetime.fromtimestamp(jetzt).isoformat(timespec="minutes"),
        "platte_belegt_gb": round(shutil.disk_usage("/").used / 1e9, 1),
        "speicher_frei_mb": speicher["MemAvailable"],
        "swap_belegt_mb": speicher["SwapTotal"] - speicher["SwapFree"],
        "laeufe": len(laeufe),
        "fehllaeufe": sum(not e.get("ok") for e in laeufe),
        "auftraege_erledigt": len(erledigt),
        "usd_je_auftrag": round(sum(kosten.values()) / len(kosten), 3) if kosten else None,
        "mails_ohne_korrektur": f"{frei} von {alle}",
    }


def tabelle(basis: dict, heute: dict) -> str:
    return "\n".join(f"{k:22} {str(basis.get(k, '-')):>18} {str(v):>18}" for k, v in heute.items())


if __name__ == "__main__":
    heute = messen()
    if "--basis" in sys.argv:
        BASIS.write_text(json.dumps(heute, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(tabelle(json.loads(BASIS.read_text(encoding="utf-8")) if BASIS.exists() else {}, heute))
