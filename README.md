# AnalytiX — Çevrimdışı Yazılım Analizi Asistanı

Türkçe proje metinlerinden aktörleri, gereksinimleri, kullanım senaryolarını, eksik bilgi sorularını ve PlantUML kullanım senaryosu diyagramı üreten bitirme projesi. Model yerel bilgisayarda Ollama ile çalışır; proje metni dışarıya gönderilmez.

## Nasıl çalışır?

1. **Aşama 1:** Aktörler ve eksik bilgi soruları çıkarılır.
2. **Aşama 2:** Gereksinimler, kullanım senaryoları ve PlantUML kodu üretilir.
3. **Doğrulama:** ID referansları, diyagram takma adları ve PlantUML derlemesi denetlenir.
4. **Self-refine:** Hata varsa modele geri bildirilir (en çok 2 tur).

Kaynak cümlesi girdi metninde birebir geçmeyen aktör ve gereksinimler `dayanaksiz_mi: true` olarak işaretlenir.

## Gereksinimler

- Python 3.10 veya üzeri
- [Ollama](https://ollama.com) ve `qwen2.5:7b` modeli
- Java ve Graphviz
- [PlantUML](https://plantuml.com/download) jar dosyası: `tools/plantuml.jar`

## Kurulum

```bash
python -m pip install -r requirements.txt
ollama pull qwen2.5:7b
```

## Çalıştırma

```bash
python main.py                    # test setinin tamamı
python main.py --rag              # yazım kuralı şablonlarıyla
python main.py --model gemma2:9b  # farklı model
```

Her senaryo bitince kaydedilir. Koşu yarıda kalırsa aynı komut kaldığı yerden devam eder. İstem veya kod değiştiğinde `outputs/checkpoints/` silinmelidir.

`--rag` seçeneği `rag/templates/` içindeki kısa notları gereksinim üretme istemine ekler; arama veya indeks kullanmaz.

## Çıktılar

| Konum | İçerik |
|---|---|
| `outputs/sonuclar.json` | Tüm senaryoların sonuçları |
| `outputs/diagrams/` | `.puml` ve `.png` diyagramları |
| `outputs/deneyler/` | Koşu özeti (CSV) |
| `outputs/checkpoints/` | Senaryo bazında ara kayıtlar |

## Klasör yapısı

| Konum | İçerik |
|---|---|
| `main.py` | Test seti çalıştırıcı |
| `pipeline/extractor.py` | Çok adımlı çıkarım ve self-refine |
| `models/schemas.py` | Pydantic şemaları |
| `validator/checker.py` | Tutarlılık ve derleme denetimi |
| `experiments/logger.py` | Deney kaydı |
| `rag/templates/` | Gereksinim yazım notları |
| `data/test_seti.json` | 20 test senaryosu ve referanslar |
| `examples/` | Örnek çıktı ve diyagram |
| `docs/ara_rapor.md` | Ara rapor |

## Durum

Geliştirme sürüyor. Referans analizler gözden geçirilme aşamasında; Precision, Recall ve F1 ölçümü henüz yapılmadı. Web arayüzü planlanmaktadır.

## Not

ISO/IEC/IEEE 29148 ücretli ve telifli bir standarttır. Standart metni veya telifli bölümleri bu depoda yer almaz.