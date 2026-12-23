"""Complete Shia Ithna Ashari Khums calculation engine across all 7 categories & 11 Maraji."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from core.maraji import MarjaProfile, get_marja


KHUMS_CATEGORIES = [
    "Surplus Annual Income (Arbah al-Makasib)",
    "Mined Products (Ma'adin)",
    "Treasure Trove (Kanz)",
    "Gems from Sea Diving (Ghaws)",
    "Mixed Halal & Haram Wealth",
    "Spoils of War (Ghana'im)",
    "Land Purchased by Dhimmi",
]

SURPLUS_SUBCATEGORIES = [
    "Cash & Bank Savings",
    "Salary & Professional Surplus",
    "Business Inventory & Capital",
    "Stocks, Mutual Funds & Crypto",
    "Gold, Silver & Unused Jewelry",
    "Real Estate / Investment Appreciation",
    "Unused Household & Personal Items",
    "Gifts (Hadiyya)",
    "Inheritance (Standard)",
    "Inheritance (Unexpected / Non-Lineal)",
    "Dowry (Mahr)",
    "Retirement / Pension / 401k",
    "Recoverable Receivables",
    "Living Expenses / Eligible Debt Deduction",
]

ACQUIRED_VIA_OPTIONS = [
    "Earned Income",
    "Gift (Hadiyya)",
    "Standard Inheritance",
    "Unexpected Inheritance",
    "Dowry (Mahr)",
    "Cleared / Previously Taxed",
    "Loan / Borrowed Funds",
]


@dataclass
class EvaluatedItem:
    id: int
    title: str
    khums_category: str
    subcategory: str
    item_nature: str
    gross_amount: float
    cleared_principal: float
    taxable_amount: float
    exempt_amount: float
    deduction_amount: float
    status: str
    fiqhi_reason: str


@dataclass
class KhumsSummary:
    marja: MarjaProfile
    gross_assets: float
    exempt_assets: float
    cleared_principal_total: float
    carryover_capital: float
    living_debt_deductions: float
    surplus_khumsable: float
    special_categories_khumsable: float
    total_khumsable_base: float
    total_khums_due: float
    sahm_imam_due: float
    sahm_sadat_due: float
    sahm_imam_paid: float
    sahm_sadat_paid: float
    total_paid: float
    remaining_balance: float
    remaining_sahm_imam: float
    remaining_sahm_sadat: float
    evaluated_items: List[EvaluatedItem]


def evaluate_khums_item(item: Dict[str, Any], marja: MarjaProfile) -> EvaluatedItem:
    """Evaluate a single Khums ledger item according to the selected Marja's rulings."""
    item_id = int(item.get("id", 0))
    title = str(item.get("title", "Item"))
    khums_cat = str(item.get("khums_category", KHUMS_CATEGORIES[0]))
    subcat = str(item.get("subcategory", "Cash & Bank Savings"))
    nature = str(item.get("item_nature", "Asset"))
    amount = max(0.0, float(item.get("amount", 0.0)))
    cleared = max(0.0, min(amount, float(item.get("cleared_principal", 0.0))))
    acquired_via = str(item.get("acquired_via", "Earned Income"))
    is_commercial = bool(item.get("is_commercial", 0))
    is_used = bool(item.get("is_used_for_living", 0))
    is_locked_ret = bool(item.get("is_locked_retirement", 0))
    extraction_cost = max(0.0, float(item.get("extraction_cost", 0.0)))

    # 1. Deductions (debts / living expenses)
    if nature == "Deduction":
        if marja.living_debt_deductible:
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=0.0,
                taxable_amount=0.0,
                exempt_amount=0.0,
                deduction_amount=amount,
                status="Deductible",
                fiqhi_reason=f"Deductible under {marja.short_name}: {marja.debt_note}",
            )
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Non-Deductible",
            fiqhi_reason="Not deductible under selected Marja.",
        )

    # 2. Special non-surplus Khums categories (Items 2..7)
    if khums_cat != KHUMS_CATEGORIES[0]:
        net_val = max(0.0, amount - extraction_cost)
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=net_val,
            exempt_amount=min(amount, extraction_cost),
            deduction_amount=0.0,
            status="Khumsable (20%)" if net_val > 0 else "Below Cost",
            fiqhi_reason=f"{khums_cat}: 20% Khums applies after deducting extraction/direct costs ({extraction_cost:,.2f}).",
        )

    # 3. Surplus Annual Income (Arbah al-Makasib) rules
    if acquired_via == "Cleared / Previously Taxed":
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=amount,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Cleared Capital)",
            fiqhi_reason="Previously Khums-paid capital (Ra's al-Mal) is exempt from repeat Khums.",
        )

    if acquired_via == "Dowry (Mahr)" or subcat == "Dowry (Mahr)":
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Mahr)",
            fiqhi_reason=f"Dowry (Mahr) is exempt from Khums under {marja.short_name}.",
        )

    if acquired_via == "Loan / Borrowed Funds":
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Loan)",
            fiqhi_reason="Borrowed principal (Qard) is not profit/income and carries no Khums.",
        )

    if is_locked_ret or (subcat == "Retirement / Pension / 401k" and marja.locked_retirement_exempt):
        if is_locked_ret:
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=0.0,
                taxable_amount=0.0,
                exempt_amount=amount,
                deduction_amount=0.0,
                status="Deferred (Locked)",
                fiqhi_reason=f"{marja.short_name}: {marja.retirement_note}",
            )

    if acquired_via == "Standard Inheritance" or subcat == "Inheritance (Standard)":
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Inheritance)",
            fiqhi_reason=f"{marja.short_name}: {marja.inheritance_note}",
        )

    if acquired_via == "Unexpected Inheritance" or subcat == "Inheritance (Unexpected / Non-Lineal)":
        if marja.unexpected_inheritance_precaution and not is_used:
            taxable = max(0.0, amount - cleared)
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=cleared,
                taxable_amount=taxable,
                exempt_amount=cleared,
                deduction_amount=0.0,
                status="Khumsable (Ihtiyat Wajib)",
                fiqhi_reason=f"{marja.short_name}: {marja.inheritance_note}",
            )
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Inheritance)",
            fiqhi_reason=f"{marja.short_name}: {marja.inheritance_note}",
        )

    if acquired_via == "Gift (Hadiyya)" or subcat == "Gifts (Hadiyya)":
        if marja.gifts_taxable and not is_used:
            taxable = max(0.0, amount - cleared)
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=cleared,
                taxable_amount=taxable,
                exempt_amount=cleared,
                deduction_amount=0.0,
                status="Khumsable (Unused Gift)",
                fiqhi_reason=f"{marja.short_name}: {marja.gifts_note}",
            )
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Gift)",
            fiqhi_reason=f"{marja.short_name}: {marja.gifts_note}",
        )

    if is_used:
        return EvaluatedItem(
            id=item_id,
            title=title,
            khums_category=khums_cat,
            subcategory=subcat,
            item_nature=nature,
            gross_amount=amount,
            cleared_principal=0.0,
            taxable_amount=0.0,
            exempt_amount=amount,
            deduction_amount=0.0,
            status="Exempt (Used in Ma'unah)",
            fiqhi_reason="Consumed/used for legitimate annual living needs (Ma'unah) during the Khums year.",
        )

    if subcat == "Real Estate / Investment Appreciation":
        if not is_commercial and marja.personal_appreciation_exempt:
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=0.0,
                taxable_amount=0.0,
                exempt_amount=amount,
                deduction_amount=0.0,
                status="Exempt (Personal Asset)",
                fiqhi_reason=f"{marja.short_name}: {marja.appreciation_note}",
            )
        if is_commercial and not marja.commercial_unrealized_taxable:
            return EvaluatedItem(
                id=item_id,
                title=title,
                khums_category=khums_cat,
                subcategory=subcat,
                item_nature=nature,
                gross_amount=amount,
                cleared_principal=0.0,
                taxable_amount=0.0,
                exempt_amount=amount,
                deduction_amount=0.0,
                status="Deferred Until Sale",
                fiqhi_reason=f"{marja.short_name}: {marja.appreciation_note}",
            )

    taxable = max(0.0, amount - cleared)
    return EvaluatedItem(
        id=item_id,
        title=title,
        khums_category=khums_cat,
        subcategory=subcat,
        item_nature=nature,
        gross_amount=amount,
        cleared_principal=cleared,
        taxable_amount=taxable,
        exempt_amount=cleared,
        deduction_amount=0.0,
        status="Khumsable (20%)" if taxable > 0 else "Cleared",
        fiqhi_reason="Surplus remaining at end of Khums year after deducting cleared principal.",
    )


def calculate_khums_summary(
    items: List[Dict[str, Any]],
    payments: List[Dict[str, Any]],
    marja_id: str,
    carryover_capital: float = 0.0,
) -> KhumsSummary:
    """Compute complete Khums liability, Sahm al-Imam, Sahm al-Sadat, and balances."""
    marja = get_marja(marja_id)
    evaluated: List[EvaluatedItem] = [evaluate_khums_item(it, marja) for it in items]

    gross_assets = sum(e.gross_amount for e in evaluated if e.item_nature != "Deduction")
    exempt_assets = sum(e.exempt_amount for e in evaluated if e.item_nature != "Deduction")
    cleared_principal_total = sum(e.cleared_principal for e in evaluated if e.item_nature != "Deduction")
    living_debt_deductions = sum(e.deduction_amount for e in evaluated if e.item_nature == "Deduction")

    surplus_taxable_raw = sum(
        e.taxable_amount
        for e in evaluated
        if e.item_nature != "Deduction" and e.khums_category == KHUMS_CATEGORIES[0]
    )
    special_taxable = sum(
        e.taxable_amount
        for e in evaluated
        if e.item_nature != "Deduction" and e.khums_category != KHUMS_CATEGORIES[0]
    )

    surplus_khumsable = max(0.0, surplus_taxable_raw - living_debt_deductions - max(0.0, carryover_capital))
    total_khumsable_base = surplus_khumsable + special_taxable

    total_khums_due = round(total_khumsable_base * 0.20, 2)
    sahm_imam_due = round(total_khums_due * 0.50, 2)
    sahm_sadat_due = round(total_khums_due - sahm_imam_due, 2)

    sahm_imam_paid = sum(float(p.get("amount", 0.0)) for p in payments if p.get("portion") == "Sahm al-Imam")
    sahm_sadat_paid = sum(float(p.get("amount", 0.0)) for p in payments if p.get("portion") == "Sahm al-Sadat")
    both_paid = sum(float(p.get("amount", 0.0)) for p in payments if p.get("portion") == "Combined (50/50)")
    sahm_imam_paid += both_paid * 0.5
    sahm_sadat_paid += both_paid * 0.5

    total_paid = round(sahm_imam_paid + sahm_sadat_paid, 2)
    remaining_balance = round(max(0.0, total_khums_due - total_paid), 2)
    remaining_imam = round(max(0.0, sahm_imam_due - sahm_imam_paid), 2)
    remaining_sadat = round(max(0.0, sahm_sadat_due - sahm_sadat_paid), 2)

    return KhumsSummary(
        marja=marja,
        gross_assets=round(gross_assets, 2),
        exempt_assets=round(exempt_assets, 2),
        cleared_principal_total=round(cleared_principal_total, 2),
        carryover_capital=round(max(0.0, carryover_capital), 2),
        living_debt_deductions=round(living_debt_deductions, 2),
        surplus_khumsable=round(surplus_khumsable, 2),
        special_categories_khumsable=round(special_taxable, 2),
        total_khumsable_base=round(total_khumsable_base, 2),
        total_khums_due=total_khums_due,
        sahm_imam_due=sahm_imam_due,
        sahm_sadat_due=sahm_sadat_due,
        sahm_imam_paid=round(sahm_imam_paid, 2),
        sahm_sadat_paid=round(sahm_sadat_paid, 2),
        total_paid=total_paid,
        remaining_balance=remaining_balance,
        remaining_sahm_imam=remaining_imam,
        remaining_sahm_sadat=remaining_sadat,
        evaluated_items=evaluated,
    )
