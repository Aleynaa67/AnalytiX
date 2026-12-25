from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

import ollama

from models.schemas import AnalizCiktisi, Asama1Ciktisi, Asama2Ciktisi
from validator.checker import tutarlilik_kontrolu

DEFAULT_MODEL = os.getenv("ANALYTIX_MODEL", "qwen2.5:7b")
ZAMAN_ASIMI_SN = float(os.getenv("ANALYTIX_TIMEOUT", "600"))
OPTIONS = {
    "temperature": 0.1,
    "seed": 42,
    "num_ctx": 8192,
    "num_predict": 4096,
}

_client = ollama.Client(timeout=ZAMAN_ASIMI_SN)


def _ollama_json(
    prompt: str,
    model: str = DEFAULT_MODEL,
    sema: dict[str, Any] | str = "json",
) -> dict[str, Any]:
    resp = _client.generate(
        model=model,
        prompt=prompt,
        format=sema,
        stream=False,
        options=OPTIONS,
    )
    if resp.get("done_reason") == "length":
        raise ValueError("Yanıt num_predict/num_ctx sınırında kesildi")
    return json.loads((resp.get("response") or "").strip())


def _asama1_aktor_ve_eksik(metin: str, model: str) -> dict[str, Any]:
    prompt = f"""
Sadece verilen Türkçe metne dayanarak aktörleri ve eksik bilgi sorularını JSON döndür.
Uydurma bilgi ekleme.

Şema:
{{
  "aktorler": [
    {{"id": "ACT-01", "ad": "...", "kaynak_cumle": "...", "dayanaksiz_mi": false}}
  ],
  "eksik_bilgi_sorulari": [
    {{"soru": "...", "neden": "..."}}
  ]
}}

Metin:
{metin}
"""
    return _ollama_json(prompt, model=model, sema=Asama1Ciktisi.model_json_schema())


def _asama2_gereksinim_ve_senaryo(
    proje_adi: str,
    metin: str,
    aktorler: list[dict[str, Any]],
    model: str,
    baglam: str = "",
) -> dict[str, Any]:
    prompt = f"""
Proje: {proje_adi}
Aktörler: {json.dumps(aktorler, ensure_ascii=False)}

Sadece verilen metne dayanarak gereksinimleri, kullanım senaryolarını ve PlantUML use-case diyagramını JSON döndür.
Her gereksinim için "ilgili_aktor_id" değeri yukarıdaki aktör ID'lerinden biri olmalı.
"tur" değeri "fonksiyonel" veya "fonksiyonel_olmayan" olmalı.
Metindeki her ayrı davranış için ayrı bir gereksinim yaz; "ve/veya" ile birleşen eylemleri böl.
Her kullanım senaryosu en az bir gereksinime bağlı olmalı.
JSON alanlarında ID'ler tireli yazılır (ACT-01, UC-01). Tiresiz biçim yalnızca PlantUML takma adlarında kullanılır.
PlantUML bir kullanım senaryosu diyagramı olmalı. Biçim örneği (adları kopyalama):
@startuml
left to right direction
actor "Garson" as ACT01
rectangle "Sipariş Sistemi" {{
  usecase "Sipariş Gir" as UC01
}}
ACT01 --> UC01
@enduml
Metinde açıkça geçmeyen varsayımlarda "dayanaksiz_mi": true yap.

Şema:
{{
  "gereksinimler": [
    {{
      "id": "REQ-01",
      "tur": "fonksiyonel",
      "tanim": "...",
      "ilgili_aktor_id": "ACT-01",
      "kaynak_cumle": "...",
      "dayanaksiz_mi": false
    }}
  ],
  "kullanim_senaryolari": [
    {{
      "id": "UC-01",
      "baslik": "...",
      "aktor_idler": ["ACT-01"],
      "bagli_gereksinim_idler": ["REQ-01"],
      "adimlar": ["..."]
    }}
  ],
  "plantuml_kodu": "@startuml\\n...\\n@enduml"
}}

Metin:
{metin}
"""
    if baglam:
        prompt = f"Yazım kuralları (proje metni değildir, buradan bilgi alma):\n{baglam}\n{prompt}"
    return _ollama_json(prompt, model=model, sema=Asama2Ciktisi.model_json_schema())


def _self_refine(
    taslak: dict[str, Any],
    hatalar: list[str],
    metin: str,
    model: str,
) -> dict[str, Any]:
    prompt = f"""
Aşağıdaki analiz JSON'unda doğrulama hataları bulundu.
Şemayı ve ID referanslarını (ACT-xx, REQ-xx, UC-xx) bozmadan yalnızca hataları düzeltip güncel JSON döndür.
Aşağıdaki girdi metninde olmayan bilgi ekleme.
JSON alanlarında ID'ler tireli olmalı (ACT-01, UC-01).
PlantUML'de her aktör 'actor "Ad" as ACT01', her senaryo 'usecase "Ad" as UC01' satırıyla tanımlanmalı.

Girdi metni:
{metin}

Hatalar:
{json.dumps(hatalar, ensure_ascii=False, indent=2)}

Mevcut JSON:
{json.dumps(taslak, ensure_ascii=False, indent=2)}
"""
    return _ollama_json(prompt, model=model, sema=AnalizCiktisi.model_json_schema())


def _id_duzelt(deger: Any) -> Any:
    """ACT01, act_1 gibi yazımları ACT-01 biçimine getirir."""
    m = re.fullmatch(r"\s*(ACT|REQ|UC)[-_ ]?(\d+)\s*", str(deger), re.IGNORECASE)
    return f"{m[1].upper()}-{int(m[2]):02d}" if m else deger


def _idleri_duzelt(analiz: AnalizCiktisi) -> AnalizCiktisi:
    for oge in [*analiz.aktorler, *analiz.gereksinimler, *analiz.kullanim_senaryolari]:
        oge.id = _id_duzelt(oge.id)
    for g in analiz.gereksinimler:
        g.ilgili_aktor_id = _id_duzelt(g.ilgili_aktor_id)
    for uc in analiz.kullanim_senaryolari:
        uc.aktor_idler = [_id_duzelt(i) for i in uc.aktor_idler]
        uc.bagli_gereksinim_idler = [_id_duzelt(i) for i in uc.bagli_gereksinim_idler]
    return analiz


def _dayanak_isaretle(analiz: AnalizCiktisi, metin: str) -> AnalizCiktisi:
    """Kaynak cümlesi metinde birebir geçmeyen öğeleri dayanaksız işaretler."""
    duz = " ".join(metin.split())
    for oge in [*analiz.aktorler, *analiz.gereksinimler]:
        kaynak = " ".join(oge.kaynak_cumle.split())
        if not kaynak or kaynak not in duz:
            oge.dayanaksiz_mi = True
    return analiz


def analiz_uret_cok_adimli(
    proje_adi: str,
    metin: str,
    model: str = DEFAULT_MODEL,
    max_refine: int = 2,
    checker_fn: Callable[[AnalizCiktisi], list[str]] | None = None,
    iz: dict[str, Any] | None = None,
    baglam: str = "",
) -> tuple[AnalizCiktisi, list[str]]:
    """Çok adımlı üretim + self-refine. (çıktı, kalan_hatalar) döndürür.

    iz verilirse refine öncesi çıktı ve hatalar da içine yazılır.
    """
    asama1 = _asama1_aktor_ve_eksik(metin, model=model)
    aktorler = asama1.get("aktorler", [])
    asama2 = _asama2_gereksinim_ve_senaryo(proje_adi, metin, aktorler, model=model, baglam=baglam)

    taslak: dict[str, Any] = {
        "eksik_bilgi_sorulari": asama1.get("eksik_bilgi_sorulari", []),
        "aktorler": aktorler,
        "gereksinimler": asama2.get("gereksinimler", []),
        "kullanim_senaryolari": asama2.get("kullanim_senaryolari", []),
        "plantuml_kodu": asama2.get("plantuml_kodu", ""),
    }

    kontrol = checker_fn or tutarlilik_kontrolu
    validated = _dayanak_isaretle(_idleri_duzelt(AnalizCiktisi.model_validate(taslak)), metin)
    hatalar = kontrol(validated)

    if iz is not None:
        iz["ilk_cikti"] = validated.model_dump(mode="json")
        iz["ilk_hatalar"] = list(hatalar)
        iz["refine_turu"] = 0

    for tur in range(1, max_refine + 1):
        if not hatalar:
            break
        try:
            yeni = _self_refine(validated.model_dump(mode="json"), hatalar, metin, model=model)
            aday = AnalizCiktisi.model_validate(yeni)
        except Exception as exc:
            # Refine başarısızsa eldeki geçerli çıktıyı koru
            if iz is not None:
                iz["refine_hatasi"] = str(exc)
            break
        validated = _dayanak_isaretle(_idleri_duzelt(aday), metin)
        hatalar = kontrol(validated)
        if iz is not None:
            iz["refine_turu"] = tur

    return validated, hatalar