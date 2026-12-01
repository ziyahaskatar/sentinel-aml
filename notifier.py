import os
import httpx

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")


def send_aml_alert(alert_payload: dict) -> None:
    if not N8N_WEBHOOK_URL:
        print(f"[AML UYARI - YEREL LOG] N8N_WEBHOOK_URL tanımlı değil. Tetiklenen veri: {alert_payload}")
        return

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.post(N8N_WEBHOOK_URL, json=alert_payload)
            response.raise_for_status()
            print(f"[AML UYARI] n8n webhook başarıyla tetiklendi (HTTP {response.status_code})")
    except httpx.HTTPError as exc:
        print(f"[AML UYARI HATASI] n8n servisine ulaşılamadı, işlem veritabanında korundu: {exc}")