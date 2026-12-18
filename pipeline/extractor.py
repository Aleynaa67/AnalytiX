from dataclasses import asdict, dataclass
import ollama
from models.schemas import AnalizCiktisi


@dataclass
class CalismaAyarlari:
    model: str = "qwen2.5:7b-instruct-q4_K_M"
    temperature: float = 0.2
    seed: int = 42
    num_ctx: int = 4096


def analiz_uret(
    metin: str,
    ayarlar: CalismaAyarlari,
    baglam_notlari: list[str] | None = None,
) -> dict:
    baglam_blogu = "\n".join(f"- {not_metni}" for not_metni in (baglam_notlari or []))
    prompt = (
        "Aşağıdaki Türkçe proje metninden aktörleri, gereksinimleri, kullanım senaryolarını ve "
        "PlantUML use-case diyagram kodunu çıkar. Metinde açıkça yer almayan çıkarımlarda "
        "'dayanaksiz_mi: true' olarak işaretle.\n\n"
        f"Tasarım İlkeleri:\n{baglam_blogu}\n\n"
        f"Proje Metni:\n{metin}"
    )

    yanit = ollama.chat(
        model=ayarlar.model,
        messages=[{"role": "user", "content": prompt}],
        format=AnalizCiktisi.model_json_schema(),
        options={
            "temperature": ayarlar.temperature,
            "seed": ayarlar.seed,
            "num_ctx": ayarlar.num_ctx,
        },
    )

    ham_icerik = yanit["message"]["content"]
    dogrulanmis = AnalizCiktisi.model_validate_json(ham_icerik)
    return {
        "ayarlar": asdict(ayarlar),
        "cikti": dogrulanmis.model_dump(),
    }