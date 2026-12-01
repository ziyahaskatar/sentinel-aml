from datetime import timedelta
from sqlalchemy.orm import Session
from schemas import TransactionRequest
from models import TransactionRecord, utc_now

HIGH_RISK_CATEGORIES = {"crypto", "gambling", "jewelry"}


def evaluate_transaction_risk(tx: TransactionRequest, db: Session) -> dict:
    score = 0
    reasons: list[str] = []

    # Kural 1: Tekil Tutar Anormalliği
    if tx.amount >= 100_000:
        score += 50
        reasons.append("Yüksek tutarlı işlem (100.000 ve üzeri)")
    elif tx.amount >= 50_000:
        score += 25
        reasons.append("Orta-yüksek tutarlı işlem (50.000 ve üzeri)")

    # Kural 2: Yurt Dışı İşlem Kontrolü
    country = tx.country_code.upper()
    if country != "TR":
        score += 30
        reasons.append(f"Yurt dışı kaynaklı işlem ({country})")

    # Kural 3: Yeni / Tanınmayan Cihaz Kontrolü
    if tx.is_new_device:
        score += 20
        reasons.append("Daha önce görülmemiş cihazdan işlem")

    # Kural 4: Yüksek Riskli Sektör (MCC) Kontrolü
    if tx.merchant_category.lower() in HIGH_RISK_CATEGORIES:
        score += 25
        reasons.append(f"Yüksek riskli sektör kategorisi ({tx.merchant_category})")

    # Kural 5: İşlem Hızı ve Parçalama (Velocity / Smurfing) Kontrolü
    five_minutes_ago = utc_now() - timedelta(minutes=5)
    recent_transactions = (
        db.query(TransactionRecord)
        .filter(
            TransactionRecord.account_id == tx.account_id,
            TransactionRecord.created_at >= five_minutes_ago,
        )
        .all()
    )

    recent_count = len(recent_transactions)
    cumulative_amount = sum(item.amount for item in recent_transactions) + tx.amount

    if recent_count >= 2:
        score += 35
        reasons.append(
            f"Yüksek işlem sıklığı: Son 5 dakikada {recent_count + 1}. işlem tespit edildi"
        )

    if tx.amount < 100_000 and cumulative_amount >= 100_000:
        score += 35
        reasons.append(
            f"Parçalı limit aşımı (Smurfing): Son 5 dakikadaki toplam tutar {cumulative_amount:,.0f} {tx.currency}"
        )

    score = min(score, 100)

    if score >= 70:
        risk_level = "HIGH"
        flagged = True
    elif score >= 40:
        risk_level = "MEDIUM"
        flagged = False
    else:
        risk_level = "LOW"
        flagged = False

    if not reasons:
        reasons.append("Olağan işlem profili, risk sinyali tespit edilmedi.")

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "flagged": flagged,
        "reasons": reasons,
    }