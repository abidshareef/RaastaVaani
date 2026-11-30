"""Simulation transaction lookup and safe PDF report download routes."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.database.session import db_session

router = APIRouter(tags=["Transactions & Reports"])


@router.get("/transactions/{transaction_id}")
def get_transaction(transaction_id: str) -> dict:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM simulation_transactions WHERE id = ?",
            (transaction_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Simulation transaction not found.")
        d = dict(row)
        d["request_payload"] = json.loads(d.pop("request_payload_json") or "{}")
        d["response_payload"] = json.loads(d.pop("response_payload_json") or "{}")
        d["report_url"] = f"/api/v1/reports/{transaction_id}"
        return d


@router.get("/reports/{transaction_id}")
def download_report(transaction_id: str) -> FileResponse:
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, report_path FROM simulation_transactions WHERE id = ?",
            (transaction_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Simulation report not found.")

    report_path = Path(row["report_path"] or "").resolve()
    if not report_path.is_file():
        raise HTTPException(status_code=404, detail="Generated PDF file is missing on server.")

    return FileResponse(
        path=str(report_path),
        media_type="application/pdf",
        filename=f"RaastaVaani_Simulation_Report_{transaction_id[:8]}.pdf",
    )
