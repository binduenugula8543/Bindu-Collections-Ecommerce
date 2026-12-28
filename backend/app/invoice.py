
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def _safe_text(value, fallback="—"):
    if value is None or str(value).strip() == "":
        return fallback

    return escape(str(value))


def _format_money(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        amount = 0.0

    return f"Rs. {amount:,.2f}"


def _format_date(value):
    if not value:
        return "Unavailable"

    if hasattr(value, "strftime"):
        return value.strftime("%d %b %Y, %I:%M %p")

    return str(value)


def generate_invoice_pdf(order):
    """
    Generate an order invoice using the saved order and item details.
    This document does not calculate GST or claim to be a tax invoice.
    """

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Bindu Collections Order Invoice {order['id']}",
        author="Bindu Collections",
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="StoreTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=25,
            textColor=colors.HexColor("#713f36"),
            alignment=TA_CENTER,
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="InvoiceHeading",
            parent=styles["Heading2"],
            fontSize=15,
            leading=19,
            alignment=TA_CENTER,
            spaceAfter=12,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
        )
    )

    styles.add(
        ParagraphStyle(
            name="RightText",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            alignment=TA_RIGHT,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TableText",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
        )
    )

    story = []

    story.append(Paragraph("BINDU COLLECTIONS", styles["StoreTitle"]))
    story.append(Paragraph("ORDER INVOICE", styles["InvoiceHeading"]))

    order_id = order.get("id")
    invoice_number = f"BC-{order_id}"

    details = [
        [
            Paragraph(
                f"<b>Invoice Reference:</b> {_safe_text(invoice_number)}",
                styles["SmallText"],
            ),
            Paragraph(
                f"<b>Order Date:</b> {_safe_text(_format_date(order.get('created_at')))}",
                styles["RightText"],
            ),
        ],
        [
            Paragraph(
                f"<b>Order Status:</b> {_safe_text(order.get('status'))}",
                styles["SmallText"],
            ),
            Paragraph(
                f"<b>Payment Status:</b> {_safe_text(order.get('payment_status', 'Pending'))}",
                styles["RightText"],
            ),
        ],
    ]

    details_table = Table(details, colWidths=[85 * mm, 85 * mm])
    details_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, -1), (-1, -1), 0.7, colors.lightgrey),
            ]
        )
    )

    story.append(details_table)
    story.append(Spacer(1, 12))

    story.append(Paragraph("<b>Customer Details</b>", styles["Heading3"]))

    customer_details = [
        [
            Paragraph(
                f"<b>Name:</b> {_safe_text(order.get('customer_name'))}",
                styles["SmallText"],
            )
        ],
        [
            Paragraph(
                f"<b>Phone:</b> {_safe_text(order.get('phone'))}",
                styles["SmallText"],
            )
        ],
        [
            Paragraph(
                f"<b>Delivery Address:</b> {_safe_text(order.get('delivery_address'))}",
                styles["SmallText"],
            )
        ],
    ]

    customer_table = Table(customer_details, colWidths=[170 * mm])
    customer_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f5f2")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    story.append(customer_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("<b>Order Items</b>", styles["Heading3"]))

    item_rows = [
        [
            "Product",
            "Category",
            "Qty",
            "Unit Price",
            "Subtotal",
        ]
    ]

    for item in order.get("items", []):
        item_rows.append(
            [
                Paragraph(
                    _safe_text(item.get("product_name"), "Product"),
                    styles["TableText"],
                ),
                Paragraph(
                    _safe_text(item.get("category")),
                    styles["TableText"],
                ),
                str(item.get("quantity", 0)),
                _format_money(item.get("unit_price")),
                _format_money(item.get("subtotal")),
            ]
        )

    if len(item_rows) == 1:
        item_rows.append(
            [
                Paragraph("No item details available", styles["TableText"]),
                "",
                "",
                "",
                "",
            ]
        )

    items_table = Table(
        item_rows,
        colWidths=[52 * mm, 32 * mm, 14 * mm, 34 * mm, 38 * mm],
        repeatRows=1,
    )

    items_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#713f36"),
                ),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                    colors.white,
                    colors.HexColor("#f8f5f2"),
                ]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    story.append(items_table)
    story.append(Spacer(1, 14))

    total_table = Table(
        [
            [
                Paragraph("<b>Total Amount</b>", styles["RightText"]),
                Paragraph(
                    f"<b>{_format_money(order.get('total_amount'))}</b>",
                    styles["RightText"],
                ),
            ]
        ],
        colWidths=[130 * mm, 40 * mm],
    )

    total_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1e8e3")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#713f36")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )

    story.append(total_table)
    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Thank you for shopping with Bindu Collections!",
            ParagraphStyle(
                name="ThankYou",
                parent=styles["Normal"],
                alignment=TA_CENTER,
                fontSize=10,
                textColor=colors.HexColor("#713f36"),
            ),
        )
    )

    story.append(Spacer(1, 5))

    story.append(
        Paragraph(
            "This document is an order invoice and is not a GST tax invoice.",
            ParagraphStyle(
                name="Disclaimer",
                parent=styles["SmallText"],
                alignment=TA_CENTER,
                textColor=colors.grey,
            ),
        )
    )

    document.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes
