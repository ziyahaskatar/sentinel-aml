from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models import TransactionRecord, User
from schemas import (
    TransactionRequest,
    TransactionRecordResponse,
    UserCreate,
    UserResponse,
    Token,
    ReviewUpdateRequest,
)
from risk_engine import evaluate_transaction_risk
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_analyst,
)
from notifier import send_aml_alert

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SentinelAML - Şüpheli İşlem Skorlama API",
    version="1.0.0",
)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "active", "service": "SentinelAML", "auth": "JWT/RBAC"}


@app.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["Authentication"])
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == user_in.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bu kullanıcı adı zaten alınmış.")

    new_user = User(
        username=user_in.username,
        hashed_password=hash_password(user_in.password),
        role=user_in.role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/auth/login", response_model=Token, tags=["Authentication"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}


@app.post("/transactions/evaluate", response_model=TransactionRecordResponse, tags=["AML Engine"])
def evaluate_transaction(
    transaction: TransactionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    risk_result = evaluate_transaction_risk(transaction, db)
    initial_review = "PENDING_REVIEW" if risk_result["flagged"] else "CLEARED"

    db_record = TransactionRecord(
        account_id=transaction.account_id,
        amount=transaction.amount,
        currency=transaction.currency,
        country_code=transaction.country_code.upper(),
        merchant_category=transaction.merchant_category,
        is_new_device=transaction.is_new_device,
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
        flagged=risk_result["flagged"],
        review_status=initial_review,
        reasons=risk_result["reasons"],
    )

    db.add(db_record)
    db.commit()
    db.refresh(db_record)

    if db_record.flagged:
        alert_payload = {
            "transaction_id": db_record.id,
            "account_id": db_record.account_id,
            "amount": db_record.amount,
            "currency": db_record.currency,
            "country_code": db_record.country_code,
            "risk_score": db_record.risk_score,
            "reasons": db_record.reasons,
            "submitted_by": current_user.username,
        }
        background_tasks.add_task(send_aml_alert, alert_payload)

    return db_record


@app.get("/transactions/flagged", response_model=list[TransactionRecordResponse], tags=["Compliance"])
def get_flagged_transactions(
    db: Session = Depends(get_db),
    analyst: User = Depends(require_analyst),
):
    return (
        db.query(TransactionRecord)
        .filter(TransactionRecord.flagged.is_(True))
        .order_by(TransactionRecord.created_at.desc())
        .all()
    )


@app.patch("/transactions/{transaction_id}/review", response_model=TransactionRecordResponse, tags=["Compliance"])
def review_transaction(
    transaction_id: int,
    decision: ReviewUpdateRequest,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_analyst),
):
    record = db.query(TransactionRecord).filter(TransactionRecord.id == transaction_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="İşlem kaydı bulunamadı.")

    record.review_status = decision.review_status
    db.commit()
    db.refresh(record)
    return record