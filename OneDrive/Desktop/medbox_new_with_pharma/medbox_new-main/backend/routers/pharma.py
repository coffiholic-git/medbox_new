"""Pharmaceutical-company dashboard API.

A company (role == "pharma") registers a medicine batch and gets back a
random code. The frontend renders that code as a QR image the company can
download and print on packaging. A patient scanning the QR in the app's
"Scan" screen sends the code to /lookup/{code} and is told the medicine
name (and batch details) straight from the manufacturer's record.

Unlike the demo-friendly caregiver routes, the company endpoints enforce
the role strictly even when REQUIRE_AUTH=0: product records must belong
to a real, signed-in company, never the shared demo identity.
"""
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend import models
from backend.database import get_db
from backend.schemas import PharmaProductCreate, PharmaProductResponse
from backend.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/pharma", tags=["Pharma companies & QR codes"])

QR_PREFIX = "MEDBOX:"


def require_pharma(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.uid.startswith("demo-") or user.role != "pharma":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign in with a pharmaceutical company account to use this.",
        )
    return user


def require_signed_in(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.uid.startswith("demo-"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to scan QR codes.")
    return user


def _to_response(product: models.PharmaProduct, company_name: str) -> PharmaProductResponse:
    return PharmaProductResponse(
        id=product.id,
        code=product.code,
        qrPayload=f"{QR_PREFIX}{product.code}",
        name=product.name,
        strength=product.strength or "",
        form=product.form or "",
        batchNumber=product.batch_number or "",
        mfgDate=product.mfg_date or "",
        expiry=product.expiry or "",
        instructions=product.instructions or "",
        company=company_name,
        createdAt=product.created_at,
    )


def _company_name(db: Session, company_id: str) -> str:
    company = db.query(models.User).filter(models.User.id == company_id).first()
    return company.display_name if company else ""


@router.post("/products", response_model=PharmaProductResponse)
def create_product(
    payload: PharmaProductCreate,
    user: CurrentUser = Depends(require_pharma),
    db: Session = Depends(get_db),
):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Medicine name is required.")
    product = models.PharmaProduct(
        code=secrets.token_urlsafe(9),  # 12 URL-safe chars, ~72 bits of entropy
        company_id=user.uid,
        name=name,
        strength=payload.strength.strip(),
        form=payload.form.strip() or "Tablet",
        batch_number=payload.batchNumber.strip(),
        mfg_date=payload.mfgDate.strip(),
        expiry=payload.expiry.strip(),
        instructions=payload.instructions.strip(),
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return _to_response(product, user.display_name or _company_name(db, user.uid))


@router.get("/products", response_model=list[PharmaProductResponse])
def list_products(user: CurrentUser = Depends(require_pharma), db: Session = Depends(get_db)):
    rows = (
        db.query(models.PharmaProduct)
        .filter(models.PharmaProduct.company_id == user.uid)
        .order_by(models.PharmaProduct.created_at.desc())
        .all()
    )
    company = user.display_name or _company_name(db, user.uid)
    return [_to_response(r, company) for r in rows]


@router.delete("/products/{product_id}")
def delete_product(product_id: str, user: CurrentUser = Depends(require_pharma), db: Session = Depends(get_db)):
    product = (
        db.query(models.PharmaProduct)
        .filter(models.PharmaProduct.id == product_id, models.PharmaProduct.company_id == user.uid)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(product)
    db.commit()
    return {"success": True}


@router.get("/lookup/{code}", response_model=PharmaProductResponse)
def lookup_product(code: str, _user: CurrentUser = Depends(require_signed_in), db: Session = Depends(get_db)):
    """Resolve a scanned QR code to the manufacturer's medicine record."""
    # Accept both the bare code and the full "MEDBOX:<code>" QR text.
    if code.startswith(QR_PREFIX):
        code = code[len(QR_PREFIX):]
    product = db.query(models.PharmaProduct).filter(models.PharmaProduct.code == code).first()
    if not product:
        raise HTTPException(status_code=404, detail="This QR code isn't registered with MedBox.")
    return _to_response(product, _company_name(db, product.company_id))
