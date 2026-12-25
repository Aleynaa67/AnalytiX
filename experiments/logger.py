import csv
from pathlib import Path

ALANLAR = [
    "id", "status", "model", "rag", "temperature", "seed", "num_ctx", "num_predict",
    "sure_sn", "refine_turu", "ilk_hata", "kalan_hata", "derlendi",
    "gereksinim_sayisi", "dayanaksiz_sayisi", "hata_mesaji",
]


def _satir(kayit: dict) -> dict:
    satir = {k: kayit.get(k, "") for k in ALANLAR}
    satir["hata_mesaji"] = kayit.get("error", "")
    if kayit["status"] == "ok":
        gereksinimler = kayit["output"]["gereksinimler"]
        satir.update(kayit.get("options", {}))
        satir["ilk_hata"] = len(kayit.get("ilk_hatalar", []))
        satir["kalan_hata"] = len(kayit["kalan_hatalar"])
        satir["gereksinim_sayisi"] = len(gereksinimler)
        satir["dayanaksiz_sayisi"] = sum(g["dayanaksiz_mi"] for g in gereksinimler)
    return satir


def csv_yaz(sonuclar: list[dict], yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("w", newline="", encoding="utf-8-sig") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=ALANLAR)
        yazici.writeheader()
        yazici.writerows(_satir(k) for k in sonuclar)
