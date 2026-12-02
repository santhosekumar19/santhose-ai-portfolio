import structlog

from core_ai_platform import SecureOllamaClient, configure_telemetry
from invoice_reconciliation.models import (
    DiscrepancyDetail,
    ExtractedInvoice,
    GoodsReceipt,
    PurchaseOrder,
    ReconciliationVerdict,
    VerdictStatus,
)

logger = structlog.get_logger(__name__)


class ReconciliationEngine:
    """Deterministic 3-way invoice reconciliation backed by SecureOllamaClient.

    The LLM is strictly confined to structured extraction (temperature=0, seed=42).
    All financial arithmetic and duplicate checks execute deterministically in Python.
    """

    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry(service_name="invoice-reconciliation")
        self.client = client or SecureOllamaClient()

    def extract_invoice(self, raw_invoice_text: str) -> ExtractedInvoice:
        """Extract structured invoice fields after prompt-injection & PII checks."""
        prompt = (
            "Extract the invoice_id, vendor_name, po_id, and line items "
            "(sku, description, quantity, unit_price) from this invoice text:\n\n"
            f"{raw_invoice_text}"
        )
        return self.client.generate_structured(
            prompt=prompt,
            response_schema=ExtractedInvoice,
            system_prompt=(
                "You are a strict financial document parser. Extract only facts present "
                "in the invoice text and return valid JSON matching the schema."
            ),
            model="llama3.2:latest",
            temperature=0.0,
            seed=42,
        )

    def reconcile(
        self,
        raw_invoice_text: str,
        purchase_order: PurchaseOrder,
        goods_receipt: GoodsReceipt,
        existing_invoice_ids: set[str] | None = None,
    ) -> ReconciliationVerdict:
        """Run extraction + deterministic 3-way matching (Invoice vs. PO vs. Receipt)."""
        invoice = self.extract_invoice(raw_invoice_text)
        seen_ids = existing_invoice_ids or set()

        invoice_total = round(sum(i.quantity * i.unit_price for i in invoice.items), 2)
        po_total = round(sum(i.quantity * i.unit_price for i in purchase_order.items), 2)
        variance = round(invoice_total - po_total, 2)

        # 1. Duplicate invoice guard (prevents double payment)
        if invoice.invoice_id in seen_ids:
            verdict = ReconciliationVerdict(
                invoice_id=invoice.invoice_id,
                po_id=invoice.po_id,
                status=VerdictStatus.DUPLICATE,
                invoice_total=invoice_total,
                po_total=po_total,
                variance_amount=variance,
                discrepancies=[
                    DiscrepancyDetail(
                        sku="ALL",
                        issue="Duplicate invoice_id already processed",
                        expected="Unique invoice_id",
                        actual=invoice.invoice_id,
                    )
                ],
                extracted_invoice=invoice,
            )
            logger.warning("reconciliation_duplicate", invoice_id=invoice.invoice_id)
            return verdict

        # 2. PO reference check
        if invoice.po_id != purchase_order.po_id:
            return ReconciliationVerdict(
                invoice_id=invoice.invoice_id,
                po_id=invoice.po_id,
                status=VerdictStatus.PO_MISMATCH,
                invoice_total=invoice_total,
                po_total=po_total,
                variance_amount=variance,
                discrepancies=[
                    DiscrepancyDetail(
                        sku="ALL",
                        issue="PO reference mismatch",
                        expected=purchase_order.po_id,
                        actual=invoice.po_id,
                    )
                ],
                extracted_invoice=invoice,
            )

        # 3. Line-by-line deterministic 3-way verification
        po_map = {item.sku: item for item in purchase_order.items}
        discrepancies: list[DiscrepancyDetail] = []
        has_price_variance = False
        has_qty_mismatch = False

        for inv_item in invoice.items:
            po_item = po_map.get(inv_item.sku)
            if po_item is None:
                has_qty_mismatch = True
                discrepancies.append(
                    DiscrepancyDetail(
                        sku=inv_item.sku,
                        issue="SKU not present on Purchase Order",
                        expected="Present on PO",
                        actual=inv_item.sku,
                    )
                )
                continue

            received_qty = goods_receipt.received_quantities.get(inv_item.sku, 0)
            if inv_item.quantity > received_qty:
                has_qty_mismatch = True
                discrepancies.append(
                    DiscrepancyDetail(
                        sku=inv_item.sku,
                        issue="Billed quantity exceeds goods received",
                        expected=str(received_qty),
                        actual=str(inv_item.quantity),
                    )
                )

            if round(inv_item.unit_price, 2) != round(po_item.unit_price, 2):
                has_price_variance = True
                discrepancies.append(
                    DiscrepancyDetail(
                        sku=inv_item.sku,
                        issue="Unit price differs from Purchase Order",
                        expected=f"{po_item.unit_price:.2f}",
                        actual=f"{inv_item.unit_price:.2f}",
                    )
                )

        if has_qty_mismatch:
            status = VerdictStatus.QTY_MISMATCH
        elif has_price_variance:
            status = VerdictStatus.PRICE_VARIANCE
        else:
            status = VerdictStatus.MATCH

        verdict = ReconciliationVerdict(
            invoice_id=invoice.invoice_id,
            po_id=invoice.po_id,
            status=status,
            invoice_total=invoice_total,
            po_total=po_total,
            variance_amount=variance,
            discrepancies=discrepancies,
            extracted_invoice=invoice,
        )
        logger.info(
            "reconciliation_completed",
            invoice_id=invoice.invoice_id,
            status=status.value,
            variance_amount=variance,
        )
        return verdict
