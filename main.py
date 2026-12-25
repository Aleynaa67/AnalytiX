from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from experiments.logger import csv_yaz
from pipeline.extractor import DEFAULT_MODEL, OPTIONS, analiz_uret_cok_adimli
from validator.checker import plantuml_derle


def _yaz(yol: Path, veri: object) -> None:
    """Yarım dosya kalmaması için önce geçici dosyaya yazar."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    gecici.replace(yol)


def main() -> None:
    parser = argparse.ArgumentParser(description="AnalytiX test seti çalıştırıcı")
    parser.add_argument("--input", default="data/test_seti.json")
    parser.add_argument("--output", default="outputs/sonuclar.json")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-refine", type=int, default=2)
    parser.add_argument("--rag", action="store_true", help="rag/templates/ notlarını isteme ekle")
    args = parser.parse_args()

    baglam = ""
    if args.rag:
        dosyalar = sorted(Path("rag/templates").glob("*.md"))
        if not dosyalar:
            parser.error("rag/templates/ içinde şablon yok")
        baglam = "\n".join(d.read_text(encoding="utf-8-sig") for d in dosyalar)

    veri = json.loads(Path(args.input).read_text(encoding="utf-8"))
    senaryolar = veri.get("scenarios", [])

    # Model veya parametre değişirse eski kayıtlar kullanılmasın
    etiket = (
        f"{args.model}_ctx{OPTIONS['num_ctx']}_pred{OPTIONS['num_predict']}"
        f"_seed{OPTIONS['seed']}_ref{args.max_refine}_v2"
    ).replace(":", "-").replace("/", "-") + ("_rag" if args.rag else "")
    klasor = Path("outputs/checkpoints") / etiket

    sonuclar = []
    for sc in senaryolar:
        sid = sc["id"]
        kayit_yolu = klasor / f"{sid}.json"

        if kayit_yolu.exists():
            sonuclar.append(json.loads(kayit_yolu.read_text(encoding="utf-8")))
            print(f"[ATLA] {sid} — kayıtlı")
            continue

        iz: dict = {}
        baslangic = time.time()
        try:
            cikti, kalan_hatalar = analiz_uret_cok_adimli(
                proje_adi=f"{sid} ({sc.get('domain', sid)})",
                metin=sc["input_text"],
                model=args.model,
                max_refine=args.max_refine,
                iz=iz,
                baglam=baglam,
            )
            kayit = {
                "id": sid,
                "status": "ok",
                "model": args.model,
                "rag": args.rag,
                "options": OPTIONS,
                "sure_sn": round(time.time() - baslangic, 1),
                "kalan_hatalar": kalan_hatalar,
                **iz,
                "girdi_metni": sc["input_text"],
                "output": cikti.model_dump(mode="json"),
            }
            puml = Path("outputs/diagrams") / f"{sid}.puml"
            puml.parent.mkdir(parents=True, exist_ok=True)
            puml.write_text(cikti.plantuml_kodu, encoding="utf-8")
            kayit["derlendi"], _ = plantuml_derle(puml)
            _yaz(kayit_yolu, kayit)
            print(f"[OK] {sid} — kalan hata: {len(kalan_hatalar)} ({kayit['sure_sn']} sn)")
        except Exception as exc:
            # Hatalılar checkpoint'e yazılmaz, sonraki koşuda yeniden denenir
            kayit = {"id": sid, "status": "error", "model": args.model, "rag": args.rag, "error": f"{type(exc).__name__}: {exc}"}
            print(f"[ERR] {sid} — {kayit['error']}")

        sonuclar.append(kayit)
        _yaz(Path(args.output), sonuclar)

    _yaz(Path(args.output), sonuclar)
    csv_yaz(sonuclar, Path("outputs/deneyler") / f"{etiket}.csv")
    tamam = [s for s in sonuclar if s["status"] == "ok"]
    hatasiz = sum(not s["kalan_hatalar"] for s in tamam)
    ilk_seferde = sum(not s.get("ilk_hatalar") for s in tamam)
    print(
        f"Tamamlandı: {len(tamam)}/{len(senaryolar)} | hatasız: {hatasiz} "
        f"| refine gerektirmeden: {ilk_seferde} -> {args.output}"
    )


if __name__ == "__main__":
    main()