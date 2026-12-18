import subprocess
from pathlib import Path
from models.schemas import AnalizCiktisi


def tutarlilik_kontrolu(analiz: AnalizCiktisi) -> list[str]:
    hatalar: list[str] = []
    aktor_idler = {a.id for a in analiz.aktorler}
    gereksinim_idler = {g.id for g in analiz.gereksinimler}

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

    return hatalar


def plantuml_derle(
    puml_yolu: Path,
    jar_yolu: Path = Path("tools/plantuml.jar"),
) -> tuple[bool, str]:
    if not jar_yolu.exists():
        return False, f"PlantUML jar bulunamadı: {jar_yolu}"

    sonuc = subprocess.run(
        ["java", "-jar", str(jar_yolu), "-tpng", str(puml_yolu)],
        capture_output=True,
        text=True,
        check=False,
    )
    if sonuc.returncode != 0:
        return False, (sonuc.stderr or sonuc.stdout).strip()
    return True, "Derleme başarılı"