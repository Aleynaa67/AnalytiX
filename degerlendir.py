"""Kullanım:
  python degerlendir.py hazirla   -> eşleştirme tablosunu oluşturur
  python degerlendir.py hesapla   -> doldurulan tablodan Precision, Recall, F1 hesaplar
"""
import csv
import json
import sys
from pathlib import Path

KAYITLAR = Path("outputs/checkpoints/qwen2.5-7b_ctx8192_pred4096_seed42_ref2_v3")
TABLO = Path("degerlendirme/eslestirme.csv")


def referanslar() -> dict:
    veri = json.loads(Path("data/test_seti.json").read_text(encoding="utf-8-sig"))
    return {
        s["id"]: {g["id"]: g for g in s["reference"]["gereksinimler"]}
        for s in veri["scenarios"]
    }


def hazirla() -> None:
    if TABLO.exists():
        sys.exit(f"{TABLO} zaten var; üzerine yazılmadı.")
    refs = referanslar()
    TABLO.parent.mkdir(exist_ok=True)
    with TABLO.open("w", newline="", encoding="utf-8-sig") as f:
        yaz = csv.writer(f, delimiter=";")
        yaz.writerow(["senaryo", "model_id", "model_tur", "model_tanim", "referanslar", "eslesen_ref"])
        for sid, ref in refs.items():
            kayit = json.loads((KAYITLAR / f"{sid}.json").read_text(encoding="utf-8"))
            liste = "\n".join(f"{i} [{g['tur']}] {g['tanim']}" for i, g in ref.items())
            for g in kayit["output"]["gereksinimler"]:
                yaz.writerow([sid, g["id"], g["tur"], g["tanim"], liste, ""])
    print(f"Hazır: {TABLO}")


def hesapla() -> None:
    refs = referanslar()
    with TABLO.open(newline="", encoding="utf-8-sig") as f:
        satirlar = list(csv.DictReader(f, delimiter=";"))
    kullanilan, hatalar, dogru = set(), [], 0
    for s in satirlar:
        deger = s["eslesen_ref"].strip().upper()
        if not deger:
            hatalar.append(f"{s['senaryo']} {s['model_id']}: boş (eşleşme yoksa - yaz)")
        elif deger != "-":
            anahtar = (s["senaryo"], deger)
            ref = refs[s["senaryo"]].get(deger)
            if ref is None:
                hatalar.append(f"{anahtar}: böyle bir referans yok")
            elif anahtar in kullanilan:
                hatalar.append(f"{anahtar}: aynı referans iki kez eşleştirilmiş")
            elif ref["tur"] != s["model_tur"]:
                hatalar.append(f"{anahtar}: tür farklı, eşleşme sayılmaz (- yaz)")
            else:
                dogru += 1
            kullanilan.add(anahtar)
    if hatalar:
        sys.exit("\n".join(hatalar))
    model_sayisi = len(satirlar)
    ref_sayisi = sum(len(r) for r in refs.values())
    p = dogru / model_sayisi if model_sayisi else 0
    r = dogru / ref_sayisi if ref_sayisi else 0
    f1 = 2 * p * r / (p + r) if p + r else 0
    print(f"Eşleşen: {dogru} | model: {model_sayisi} | referans: {ref_sayisi}")
    print(f"Precision: {p:.2f}  Recall: {r:.2f}  F1: {f1:.2f}")


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else ""
    {"hazirla": hazirla, "hesapla": hesapla}.get(komut, lambda: print(__doc__))()
