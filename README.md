 HEAD
# AnalytiX

# AnalytiX — Çevrimdışı Yazılım Analizi Asistanı

16 GB RAM kapasiteli yerel bilgisayarlarda çalışan, Türkçe proje metinlerinden yapılandırılmış analiz çıktıları (Pydantic JSON) ve PlantUML diyagramları üreten bitirme projesi deposu.

## Yapı
- `docs/ara_rapor.md`: Bitirme projesi ara raporu taslağı
- `models/schemas.py`: Pydantic veri şemaları
- `pipeline/extractor.py`: Ollama tabanlı çıkarım iskeleti
- `validator/checker.py`: Aktör/senaryo tutarlılık ve yerel PlantUML derleme kontrolü
- `examples/`: Örnek girdi/çıktı ve PlantUML dosyaları

## Not
ISO/IEC/IEEE 29148 ücretli ve telifli bir standarttır; standart metni veya telifli bölümleri bu depoda yer almaz.
ba3081f (feat: add AnalytiX schemas, pipeline, validator, examples, and ara rapor)
