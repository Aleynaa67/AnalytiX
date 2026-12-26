import csv
from degerlendir import TABLO, referanslar

refs = referanslar()
with TABLO.open(newline="", encoding="utf-8-sig") as f:
    satirlar = list(csv.DictReader(f, delimiter=";"))

for no, s in enumerate(satirlar, 1):
    if s["eslesen_ref"].strip():
        continue
    ref = refs[s["senaryo"]]
    dolu = {x["eslesen_ref"] for x in satirlar if x["senaryo"] == s["senaryo"]}
    secenek = [i for i in ref if ref[i]["tur"] == s["model_tur"] and i not in dolu]
    print(f"\n--- {no}/{len(satirlar)}  {s['senaryo']} ---")
    print("MODEL:", s["model_tanim"])
    for n, i in enumerate(secenek, 1):
        print(f"  {n}) {ref[i]['tanim']}")
    print("  0) Hiçbiri    q) Çık")
    cevap = ""
    while cevap != "q" and not (cevap.isdecimal() and int(cevap) <= len(secenek)):
        cevap = input("Numara: ").strip()
    if cevap == "q":
        break
    s["eslesen_ref"] = secenek[int(cevap) - 1] if int(cevap) else "-"
    with TABLO.open("w", newline="", encoding="utf-8-sig") as f:
        yaz = csv.DictWriter(f, fieldnames=satirlar[0].keys(), delimiter=";")
        yaz.writeheader()
        yaz.writerows(satirlar)