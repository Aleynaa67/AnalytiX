from typing import Literal
from pydantic import BaseModel, Field


class EksikBilgiSorusu(BaseModel):
    soru: str = Field(..., description="Belirsizliği gidermek için kullanıcıya yöneltilecek net soru")
    neden: str = Field(..., description="Hangi bilginin eksik veya muğlak olduğu")


class Aktor(BaseModel):
    id: str = Field(..., description="Örn. ACT-01")
    ad: str
    kaynak_cumle: str
    dayanaksiz_mi: bool = False


class Gereksinim(BaseModel):
    id: str = Field(..., description="Örn. REQ-01")
    tur: Literal["fonksiyonel", "fonksiyonel_olmayan"]
    tanim: str
    ilgili_aktor_id: str
    kaynak_cumle: str
    dayanaksiz_mi: bool = False


class KullanimSenaryosu(BaseModel):
    id: str = Field(..., description="Örn. UC-01")
    baslik: str
    aktor_idler: list[str]
    bagli_gereksinim_idler: list[str]
    adimlar: list[str]


class Asama1Ciktisi(BaseModel):
    aktorler: list[Aktor]
    eksik_bilgi_sorulari: list[EksikBilgiSorusu]


class Asama2Ciktisi(BaseModel):
    gereksinimler: list[Gereksinim]
    kullanim_senaryolari: list[KullanimSenaryosu]
    plantuml_kodu: str


class AnalizCiktisi(BaseModel):
    eksik_bilgi_sorulari: list[EksikBilgiSorusu] = Field(default_factory=list)
    aktorler: list[Aktor] = Field(default_factory=list)
    gereksinimler: list[Gereksinim] = Field(default_factory=list)
    kullanim_senaryolari: list[KullanimSenaryosu] = Field(default_factory=list)
    plantuml_kodu: str = ""