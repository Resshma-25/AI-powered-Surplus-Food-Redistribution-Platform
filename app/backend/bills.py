"""Generate a donation receipt for one confirmed handover."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from sqlalchemy import select

from auth import current
from db import Session
from models import HandoverRecord

router = APIRouter(prefix="/api")
regular, bold = "Helvetica", "Helvetica-Bold"
for directory, normal, heavy in [
    ("C:/Windows/Fonts", "segoeui.ttf", "segoeuib.ttf"),
    ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
]:
    if all((Path(directory) / font).is_file() for font in (normal, heavy)):
        regular, bold = "ReceiptRegular", "ReceiptBold"
        pdfmetrics.registerFont(TTFont(regular, str(Path(directory) / normal)))
        pdfmetrics.registerFont(TTFont(bold, str(Path(directory) / heavy)))
        break


def render_bill(record):
    request = record.request
    food = request.donation
    number = f"FR-{record.id:08d}"
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, leftMargin=42, rightMargin=42,
                            topMargin=95, bottomMargin=75, title=f"Donation receipt {number}",
                            author="FoodRescue")
    green, muted = "#103D30", "#526A62"

    def frame(canvas, document):
        canvas.setFillColor(HexColor(green))
        canvas.roundRect(42, 765, doc.width, 42, 10, fill=1, stroke=0)
        canvas.setFillColorRGB(1, 1, 1)
        canvas.setFont(bold, 16)
        canvas.drawString(58, 780, "FoodRescue")
        canvas.setFont(bold, 11)
        canvas.drawRightString(537, 782, number)
        canvas.setFillColor(HexColor(muted))
        canvas.setFont(regular, 9)
        canvas.drawString(48, 42, "FoodRescue   /   Donation acknowledgement")
        canvas.drawRightString(547, 42, f"Page {document.page}")

    def line(value, size=11, strong=False, color=green):
        return Paragraph(escape(str(value)), ParagraphStyle("text", fontName=bold if strong else regular,
                         fontSize=size, leading=size*1.45, textColor=HexColor(color)))

    def section(rows, shade="#F1F6F0"):
        return Table([[line(label, 10, True), line(value)] for label, value in rows],
                     colWidths=[135, doc.width-147], style=TableStyle([
                         ("BACKGROUND", (0,0), (-1,-1), HexColor(shade)),
                         ("VALIGN", (0,0), (-1,-1), "TOP"),
                         ("LEFTPADDING", (0,0), (-1,-1), 12),
                         ("TOPPADDING", (0,0), (-1,-1), 9),
                         ("BOTTOMPADDING", (0,0), (-1,-1), 9)]))

    story = [
        line("Donation receipt", 25, True),
        line(f"Confirmed on {record.created_at:%d %b %Y, %H:%M}    /    Request #{request.id}    /    Donation #{food.id}", 10, color=muted),
        Spacer(1, 22),
        section([("Food provider", food.provider.name), ("Receiving NGO", request.ngo.name),
                 ("Collection", "NGO self-pickup" if request.self_pickup else "Volunteer delivery")]),
        Spacer(1, 18),
        section([("Food", food.name), ("Category", food.category),
                 ("Quantity received", f"{record.quantity.normalize():f} {food.unit}")], "#F7F8F5"),
        Spacer(1, 18),
        section([("Amount due", "INR 0.00")], "#DCF3BD"),
        Spacer(1, 18),
        line("The receiving NGO confirmed this food donation. No payment is due.", 10),
        line("This receipt does not establish a monetary value or certify a tax deduction.", 9, color=muted),
    ]
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return output.getvalue()


@router.get("/requests/{request_id}/bill.pdf", response_class=Response,
            responses={200: {"content": {"application/pdf": {}}}})
def bill(request_id: int, user=Depends(current)):
    with Session() as db:
        record = db.scalar(select(HandoverRecord).where(HandoverRecord.request_id == request_id))
        if not record or record.request.status != "RECEIVED" or (
            user.role != "ADMIN" and user.id not in
            (record.request.ngo.owner_id, record.request.donation.provider.owner_id)
        ):
            raise HTTPException(404, "Confirmed bill unavailable.")
        return Response(render_bill(record), media_type="application/pdf", headers={
            "Content-Disposition": f'attachment; filename="FoodRescue-FR-{record.id:08d}.pdf"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        })
