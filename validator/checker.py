import re
import subprocess
import tempfile
from pathlib import Path

from models.schemas import AnalizCiktisi

JAR_YOLU = Path("tools/plantuml.jar")


def tutarlilik_kontrolu(analiz: AnalizCiktisi) -> list[str]:
    hatalar: list[str] = []
    aktor_idler = {a.id for a in analiz.aktorler}
    gereksinim_idler = {g.id for g in analiz.gereksinimler}

    for ad, liste in (
        ("aktör", analiz.aktorler),
        ("gereksinim", analiz.gereksinimler),
        ("senaryo", analiz.kullanim_senaryolari),
    ):
        idler = [x.id for x in liste]
        for tekrar in sorted({i for i in idler if idler.count(i) > 1}):
            hatalar.append(f"Yinelenen {ad} ID: {tekrar}")

    for g in analiz.gereksinimler:
        if g.ilgili_aktor_id not in aktor_idler:
            hatalar.append(f"{g.id}: tanımlı olmayan aktör ID '{g.ilgili_aktor_id}'")

    for uc in analiz.kullanim_senaryolari:
        for a_id in uc.aktor_idler:
            if a_id not in aktor_idler:
                hatalar.append(f"{uc.id}: tanımlı olmayan aktör ID '{a_id}'")
        for g_id in uc.bagli_gereksinim_idler:
            if g_id not in gereksinim_idler:
                hatalar.append(f"{uc.id}: tanımlı olmayan gereksinim ID '{g_id}'")

    return hatalar + _diyagram_kontrolu(analiz)


def _diyagram_kontrolu(analiz: AnalizCiktisi) -> list[str]:
    kod = analiz.plantuml_kodu.strip()
    if not (kod.startswith("@startuml") and kod.endswith("@enduml")):
        return ["PlantUML kodu @startuml ile başlayıp @enduml ile bitmeli"]

    hatalar: list[str] = []
    takma_adlar = set(re.findall(r"\bas\s+(\w+)", kod))
    beklenen = {x.id.replace("-", "") for x in [*analiz.aktorler, *analiz.kullanim_senaryolari]}
    for eksik in sorted(beklenen - takma_adlar):
        hatalar.append(f"Diyagramda '{eksik}' takma adlı öğe yok")
    for fazla in sorted(takma_adlar - beklenen):
        if re.fullmatch(r"(ACT|UC)\d+", fazla):
            hatalar.append(f"Diyagramdaki '{fazla}' JSON'da tanımlı değil")

    with tempfile.TemporaryDirectory() as klasor:
        yol = Path(klasor) / "diyagram.puml"
        yol.write_text(kod, encoding="utf-8")
        basarili, mesaj = plantuml_derle(yol)
    if not basarili:
        hatalar.append(f"PlantUML derleme hatası: {mesaj}")
    return hatalar


def plantuml_derle(puml_yolu: Path, jar_yolu: Path = JAR_YOLU) -> tuple[bool, str]:
    if not jar_yolu.exists():
        # Kurulum sorunu modele geri bildirilmemeli
        raise FileNotFoundError(f"PlantUML jar bulunamadı: {jar_yolu}")

    sonuc = subprocess.run(
        ["java", "-jar", str(jar_yolu), "-charset", "UTF-8", "-tpng", str(puml_yolu)],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if sonuc.returncode != 0:
        return False, (sonuc.stderr or sonuc.stdout).strip()
    return True, "Derleme başarılı"