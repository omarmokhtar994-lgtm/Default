# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CC (owner, 2026-12-08: "Something to track HC changes WoW and to be captured also"): the Headcount page, its reasons and its download."""
from __future__ import annotations

import io
from datetime import date
from typing import Any, Optional

from flask import abort, flash, g, redirect, render_template, request, send_file, url_for
from openpyxl import Workbook
from openpyxl.styles import Font

from ..app import clean_program
from ..auth import login_required
from ..headcount import REASONS

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
SPANS = (12, 26, 52)


def signed(n: Optional[int]) -> str:
    """+2, −2 (a real minus sign) or 0; an empty text when there is nothing to compare with."""
    return "" if n is None else "0" if n == 0 else f"+{n}" if n > 0 else f"−{-n}"


def register(app, ctx) -> None:  # type: ignore[no-untyped-def]
    def _unit() -> str:
        access = ctx._access()
        key = clean_program(request.values.get("program", ""))
        if key:
            if not access.can_open(key) or not access.book.unit(key):
                abort(403 if not access.can_open(key) else 404)
            return key
        units = [k for p in access.programs() for k in p["units"]]
        if not units:
            abort(404)
        return units[0]

    def _span() -> int:
        value = request.values.get("weeks", "12")
        return int(value) if value.isdigit() and int(value) in SPANS else 12

    @app.route("/headcount")
    @login_required
    def headcount_page():  # type: ignore[no-untyped-def]
        key, weeks = _unit(), _span()
        found = app.extensions["headcount"].weeks(key, last=weeks)
        rows = found["rows"]
        kept = [r for r in rows if not r["missing"]]
        q = " ".join(request.args.get("q", "").split())[:80]
        latest = kept[-1] if kept else None
        compared = [r for r in kept if r["compared_with"] is not None]
        return render_template("headcount.html", key=key, label=ctx._access().book.label(key), rows=rows, latest=latest, weeks=weeks,
                               spans=SPANS, monthly=found["monthly"], reasons=REASONS, signed=signed,
                               joined_n=sum(len(r["joined"]) for r in compared), left_n=sum(len(r["left"]) for r in compared),
                               moves=_found(reversed(kept), q), q=q, nav_active="headcount")

    def _found(weeks, q: str) -> list:  # type: ignore[no-untyped-def]
        """The weeks with someone who joined, left or was renamed; with ``q``, only the people whose name or Emp ID holds it."""
        out = []
        needle = q.casefold()
        for r in weeks:
            def hit(n: str, info: Any) -> bool:
                return not needle or needle in n.casefold() or needle in (info.get("emp_id") or "").casefold()
            row = dict(r, joined=[n for n in r["joined"] if hit(n, r["names"][n])], left=[n for n in r["left"] if hit(n, r["gone"][n])],
                       renamed=[x for x in r["renamed"] if not needle or any(needle in s.casefold() for s in x)])
            if row["joined"] or row["left"] or row["renamed"]:
                out.append(row)
        return out

    @app.route("/headcount/reason", methods=["POST"])
    @login_required
    def headcount_reason():  # type: ignore[no-untyped-def]
        key = _unit()
        name, kind, reason = request.form.get("name", ""), request.form.get("kind", ""), request.form.get("reason", "")
        try:
            week = date.fromisoformat(request.form.get("week", ""))
            app.extensions["headcount"].set_reason(key, week, name, kind, reason, request.form.get("note", ""), g.user["id"])
        except ValueError as exc:
            flash(str(exc) if "Invalid isoformat" not in str(exc) else "Pick a week.")
        else:
            ctx._record("headcount_reason_saved", program=key, week_start=week.isoformat(), subject=name, detail=f"{kind}: {reason}")
            flash(f"Saved: {name} {kind}, {reason}.")
        return redirect(url_for("headcount_page", program=key, weeks=request.form.get("weeks") or None, _anchor="moves"), code=303)

    @app.route("/headcount.xlsx")
    @login_required
    def headcount_xlsx():  # type: ignore[no-untyped-def]
        key, weeks = _unit(), _span()
        rows = app.extensions["headcount"].weeks(key, last=weeks)["rows"]
        wb = Workbook()
        ws = wb.active
        ws.title = "Weeks"
        ws.append(["Week starting", "Headcount", "Working", "On leave all week", "Joined", "Left", "Net change", "Attrition %", "Compared with"])
        for r in rows:
            if r["missing"]:
                ws.append([r["week"].isoformat(), "No schedule"])
            else:
                ws.append([r["week"].isoformat(), r["hc"], r["working"], r["on_leave"], len(r["joined"]), len(r["left"]), r["net"],
                           r["attrition"], r["compared_with"].isoformat() if r["compared_with"] else None])
        moves = wb.create_sheet("Joined and left")
        moves.append(["Week starting", "Name", "Joined or left", "Reason", "Note", "Team manager"])
        for r in rows:
            for kind in ("joined", "left"):
                for n in [] if r["missing"] else r[kind]:
                    why: Any = r["reasons"].get((kind, n)) or {}
                    tm = r["tm"].get(n, "") if kind == "joined" else ""
                    moves.append([r["week"].isoformat(), n, "Joined" if kind == "joined" else "Left", why.get("reason", ""), why.get("note", ""), tm])
        for sheet in (ws, moves):
            for cell in sheet[1]:
                cell.font = Font(bold=True)
        out = io.BytesIO()
        wb.save(out)
        out.seek(0)
        return send_file(out, as_attachment=True, download_name=f"Headcount_{key.replace(' ', '_')}.xlsx", mimetype=XLSX)
