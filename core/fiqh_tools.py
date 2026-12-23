"""Advanced Shia Ithna Ashari fiqh tools: Mixed Wealth/Radd al-Mazalim, Dastgardan, Catch-Up, & Statement."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Any, Dict, List

from core.khums_engine import KhumsSummary


@dataclass
class MixedWealthResult:
    action_type: str
    khums_due: float
    radd_al_mazalim_due: float
    return_to_owner_due: float
    ruling_explanation: str


def evaluate_mixed_wealth_ruling(
    knows_amount: bool,
    knows_owner: bool,
    total_mixed_amount: float,
    known_haram_amount: float = 0.0,
) -> MixedWealthResult:
    """Determine exact Ja'fari ruling for Halal wealth mixed with Haram."""
    total = max(0.0, float(total_mixed_amount))
    haram = max(0.0, min(total, float(known_haram_amount)))

    if knows_owner and knows_amount:
        return MixedWealthResult(
            action_type="Return to Known Owner",
            khums_due=0.0,
            radd_al_mazalim_due=0.0,
            return_to_owner_due=round(haram, 2),
            ruling_explanation="Since both the exact Haram amount and its rightful owner are known, you must return that exact amount to the owner (no Khums applies).",
        )
    if knows_amount and not knows_owner:
        return MixedWealthResult(
            action_type="Radd al-Mazalim (Charity for Unknown Owner)",
            khums_due=0.0,
            radd_al_mazalim_due=round(haram, 2),
            return_to_owner_due=0.0,
            ruling_explanation="Since the exact Haram amount is known but the owner cannot be identified, pay that exact amount as Radd al-Mazalim to the poor (with Marja/Wakil permission by precaution).",
        )
    if not knows_amount and knows_owner:
        return MixedWealthResult(
            action_type="Settle / Musalaha with Known Owner",
            khums_due=0.0,
            radd_al_mazalim_due=0.0,
            return_to_owner_due=round(haram, 2),
            ruling_explanation="When the owner is known but the exact amount is uncertain, reach a mutual settlement (Musalaha) with the owner for the estimated/certain minimum-to-maximum range.",
        )
    # Neither amount nor owner is known -> 20% Khums on the entire mixed sum
    khums = round(total * 0.20, 2)
    return MixedWealthResult(
        action_type="20% Khums on Entire Mixed Wealth",
        khums_due=khums,
        radd_al_mazalim_due=0.0,
        return_to_owner_due=0.0,
        ruling_explanation="When neither the Haram amount nor the owner is known, paying 20% Khums on the entire mixed wealth purifies the remaining 80%.",
    )


def calculate_dastgardan_schedule(
    total_khums_due: float,
    upfront_payment: float,
    months: int,
) -> Dict[str, Any]:
    """Calculate a Dastgardan (Wakil-authorized installment settlement) schedule."""
    total = max(0.0, float(total_khums_due))
    upfront = max(0.0, min(total, float(upfront_payment)))
    remaining = round(total - upfront, 2)
    m = max(1, int(months))
    monthly_total = round(remaining / m, 2)
    monthly_imam = round(monthly_total * 0.5, 2)
    monthly_sadat = round(monthly_total - monthly_imam, 2)
    return {
        "total_khums_due": round(total, 2),
        "upfront_payment": round(upfront, 2),
        "financed_balance": remaining,
        "months": m,
        "monthly_installment": monthly_total,
        "monthly_sahm_imam": monthly_imam,
        "monthly_sahm_sadat": monthly_sadat,
    }


def calculate_first_time_catchup(
    purchase_price: float,
    current_market_value: float,
    is_essential_living_item: bool,
    funded_by_earned_income: bool,
) -> Dict[str, Any]:
    """Estimate first-time Khums catch-up for previously untaxed assets."""
    p_price = max(0.0, float(purchase_price))
    c_val = max(0.0, float(current_market_value))

    if not funded_by_earned_income:
        return {
            "valuation_basis": "Exempt (Non-Earned Source)",
            "khumsable_value": 0.0,
            "khums_due": 0.0,
            "note": "Assets acquired via Mahr or standard Inheritance do not carry Khums.",
        }
    if is_essential_living_item:
        # Used for Ma'unah after Khums year passed on the money used to buy it -> typically purchase price (Qimat al-Shira')
        khums = round(p_price * 0.20, 2)
        return {
            "valuation_basis": "Purchase Price (Qimat al-Shira')",
            "khumsable_value": round(p_price, 2),
            "khums_due": khums,
            "note": "For essential living items bought with untaxed prior-year savings, Khums is generally due on the original purchase price (consult your Wakil for exact Musalaha).",
        }
    khums = round(c_val * 0.20, 2)
    return {
        "valuation_basis": "Current Market Value (Qimat al-Yawm)",
        "khumsable_value": round(c_val, 2),
        "khums_due": khums,
        "note": "Surplus/non-essential or commercial assets held without Khums are generally assessed at current market value (Qimat al-Yawm).",
    }


def generate_annual_statement_html(
    user: Dict[str, Any],
    profile: Dict[str, Any],
    active_year: Dict[str, Any],
    summary: KhumsSummary,
    zakat_records: List[Dict[str, Any]],
    zakat_payments: List[Dict[str, Any]],
) -> str:
    """Generate a clean, printable HTML Annual Khums & Zakat Clearance Statement."""
    cur = escape(str(profile["currency"]))
    z_due = sum(float(r["zakat_due_cash"]) for r in zakat_records)
    z_paid = sum(float(p["amount"]) for p in zakat_payments)
    z_rem = max(0.0, z_due - z_paid)

    item_rows = "".join(
        f"<tr><td>{escape(it.title)}</td><td>{escape(it.subcategory)}</td>"
        f"<td>{cur} {it.gross_amount:,.2f}</td><td>{cur} {it.taxable_amount:,.2f}</td>"
        f"<td>{escape(it.status)}</td></tr>"
        for it in summary.evaluated_items
    ) or "<tr><td colspan='5'>No Khums items recorded.</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Rukum Sharia - Annual Statement</title>
<style>
  body {{ font-family: Arial, sans-serif; color: #0f172a; margin: 32px; line-height: 1.5; }}
  h1 {{ margin-bottom: 4px; color: #047857; }}
  .meta {{ color: #475569; font-size: 0.9rem; margin-bottom: 20px; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }}
  .box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; background: #f8fafc; }}
  .label {{ font-size: 0.78rem; text-transform: uppercase; color: #64748b; }}
  .val {{ font-size: 1.2rem; font-weight: 700; margin-top: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 12px; margin-bottom: 24px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; font-size: 0.88rem; }}
  th {{ background: #f1f5f9; }}
</style>
</head>
<body>
  <h1>Rukum Sharia — Annual Khums & Zakat Statement</h1>
  <div class="meta">
    Account: <b>{escape(str(user['full_name']))}</b> (@{escape(str(user['username']))}) |
    Profile: <b>{escape(str(profile['name']))}</b> |
    Marja: <b>{escape(summary.marja.name)}</b> |
    Khums Year: <b>{escape(str(active_year['year_label']))}</b> ({escape(str(active_year['start_date']))} to {escape(str(active_year['end_date']))}) |
    Generated: {date.today().isoformat()}
  </div>

  <h2>Khums Summary (20%)</h2>
  <div class="grid">
    <div class="box"><div class="label">Net Khumsable Base</div><div class="val">{cur} {summary.total_khumsable_base:,.2f}</div></div>
    <div class="box"><div class="label">Total Khums Due (20%)</div><div class="val">{cur} {summary.total_khums_due:,.2f}</div></div>
    <div class="box"><div class="label">Remaining Khums Balance</div><div class="val">{cur} {summary.remaining_balance:,.2f}</div></div>
    <div class="box"><div class="label">Sahm al-Imam (50%)</div><div class="val">{cur} {summary.sahm_imam_due:,.2f}</div></div>
    <div class="box"><div class="label">Sahm al-Sadat (50%)</div><div class="val">{cur} {summary.sahm_sadat_due:,.2f}</div></div>
    <div class="box"><div class="label">Total Khums Paid</div><div class="val">{cur} {summary.total_paid:,.2f}</div></div>
  </div>

  <h3>Evaluated Khums Items</h3>
  <table>
    <thead><tr><th>Item</th><th>Subcategory</th><th>Gross</th><th>Khumsable</th><th>Status</th></tr></thead>
    <tbody>{item_rows}</tbody>
  </table>

  <h2>Zakat Summary</h2>
  <div class="grid">
    <div class="box"><div class="label">Total Zakat Assessed</div><div class="val">{cur} {z_due:,.2f}</div></div>
    <div class="box"><div class="label">Total Zakat Paid</div><div class="val">{cur} {z_paid:,.2f}</div></div>
    <div class="box"><div class="label">Remaining Zakat Balance</div><div class="val">{cur} {z_rem:,.2f}</div></div>
  </div>
</body>
</html>
"""
