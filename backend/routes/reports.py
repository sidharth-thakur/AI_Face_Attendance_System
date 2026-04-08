"""
Reports API endpoints — CSV and PDF download.
"""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from database import get_store
import reports as report_gen


router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/csv")
def download_csv(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    class_: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    store=Depends(get_store),
):
    """Download attendance report as CSV."""
    return report_gen.generate_csv(
        store, date_from=date_from, date_to=date_to, class_=class_, status=status
    )


@router.get("/pdf")
def download_pdf(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    class_: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    store=Depends(get_store),
):
    """Download attendance report as PDF."""
    return report_gen.generate_pdf(
        store, date_from=date_from, date_to=date_to, class_=class_, status=status
    )
