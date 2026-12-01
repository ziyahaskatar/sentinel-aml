# SentinelAML — Gerçek Zamanlı Şüpheli İşlem (Fraud / AML) Skorlama ve Uyarı Servisi

**SentinelAML**, finansal işlemleri gerçek zamanlı olarak risk kurallarından ve zaman penceresi (velocity) analizinden geçiren, yüksek riskli işlemleri rol bazlı uyum paneline düşüren ve olay güdümlü (event-driven) mimariyle yapay zeka destekli **Şüpheli İşlem Bildirimi (SAR)** raporu üreten bir backend servisidir.

## Sistem Mimarisi ve Veri Akışı

1. **Veri Doğrulama (Pydantic):** Gelen işlem istekleri (`POST /transactions/evaluate`) tip, tutar ve alan kısıtlamalarına göre doğrulanır.
2. **Hibrit Risk Motoru (`risk_engine.py`):** İşlemler hem statik kurallara (tutar eşiği, yurt dışı kaynak, yeni cihaz, yüksek riskli sektör) hem de geçmiş veritabanı kayıtlarına dayalı **Smurfing / Velocity** analizine (son 5 dakikadaki işlem sıklığı ve parçalı limit aşımı) göre 0–100 arasında puanlanır.
3. **Veritabanı Kalıcılığı (SQLAlchemy ORM):** Tüm işlemler ve risk gerekçeleri denetim izi (audit trail) oluşturacak şekilde ilişkisel veritabanına kaydedilir.
4. **Kimlik Doğrulama ve Yetkilendirme (JWT & RBAC):** `client` rolü yalnızca işlem iletebilirken, `analyst` rolü şüpheli işlemleri listeleyip (`GET /transactions/flagged`) onaylayabilir veya bloke edebilir (`PATCH /transactions/{id}/review`).
5. **Olay Güdümlü AI Uyarı Hattı (`BackgroundTasks` + n8n + Gemini):** Risk skoru `70` ve üzerine çıkan işlemler ana HTTP yanıtını geciktirmeden arka planda n8n Webhook'una iletilir; Google Gemini tarafından 3 maddelik yapılandırılmış SAR özetine dönüştürülerek uyum analistine e-posta olarak gönderilir.

## Teknoloji Yığını

* **Backend:** Python, FastAPI, Uvicorn, Pydantic
* **Veritabanı:** SQLite (SQLAlchemy ORM — PostgreSQL geçişine uyumlu)
* **Güvenlik:** PyJWT, bcrypt, OAuth2 Bearer Token (RBAC)
* **Otomasyon & AI:** n8n, Google Gemini API, Gmail Entegrasyonu, HTTPX

## Kurulum ve Çalıştırma

1. Depoyu klonlayın ve sanal ortam oluşturun:
   ```bash
   git clone [https://github.com/](https://github.com/)ziyahaskatar/sentinel-aml.git
   cd sentinel-aml
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt