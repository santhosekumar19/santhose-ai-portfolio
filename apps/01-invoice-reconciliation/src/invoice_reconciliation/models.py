from enum import Enum
from pydantic import BaseModel, Field


class VerdictStatus(str, Enum):
    MATCH = "MATCH"
    PRICE_VARIANCE = "PRICE_VARIANCE"
    QTY_MISMATCH = "QTY_MISMATCH"
    DUPLICATE = "DUPLICATE"
    PO_MISMATCH = "PO_MISMATCH"


class LineItem(BaseModel):
    sku: str = Field(..., min_length=1)
    description: str = Field(default="")
    quantity: int = Field(..., ge=0)
    unit_price: float = Field(..., ge=0.0)


class ExtractedInvoice(BaseModel):
    invoice_id: str = Field(..., min_length=1)
    vendor_name: str = Field(..., min_length=1)
    po_id: str = Field(..., min_length=1)
    items: list[LineItem] = Field(default_factory=list)


class PurchaseOrder(BaseModel):
    po_id: str
    vendor_name: str
    items: list[LineItem]


class GoodsReceipt(BaseModel):
    receipt_id: str
    po_id: str
    received_quantities: dict[str, int]


class DiscrepancyDetail(BaseModel):
    sku: str
    issue: str
    expected: str
    actual: str


class ReconciliationVerdict(BaseModel):
    invoice_id: str
    po_id: str
    status: VerdictStatus
    invoice_total: float
    po_total: float
    variance_amount: float
    discrepancies: list[DiscrepancyDetail] = Field(default_factory=list)
    extracted_invoice: ExtractedInvoice
