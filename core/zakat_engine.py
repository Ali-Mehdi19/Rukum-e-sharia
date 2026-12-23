"""Shia Ithna Ashari (Ja'fari) Zakat al-Mal & Zakat al-Fitrah calculation engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


# 8 Quranic Masarif (Categories of Zakat Recipients - Surah Al-Tawbah 9:60)
ZAKAT_MASARIF = [
    "1. Al-Fuqara (The Poor)",
    "2. Al-Masakin (The Needy)",
    "3. Al-'Amilin 'Alayha (Zakat Administrators)",
    "4. Al-Mu'allafatu Qulubuhum (Inclined Hearts)",
    "5. Fi al-Riqab (Freeing Captives / Bondage)",
    "6. Al-Gharimin (Those in Debt)",
    "7. Fi Sabilillah (In the Cause of Allah)",
    "8. Ibn al-Sabil (Stranded Travelers)",
]

# Classical Nisab constants in Shia Ithna Ashari Fiqh
GOLD_NISAB_TIER1_GRAMS = 64.8   # 15 Mithqal Shar'i
GOLD_NISAB_TIER2_GRAMS = 86.4   # 20 Mithqal Shar'i (standard modern benchmark ~85g)
SILVER_NISAB_TIER1_GRAMS = 334.8 # 105 Mithqal
SILVER_NISAB_TIER2_GRAMS = 446.4 # 140 Mithqal
CROP_NISAB_KG = 847.0            # ~300 Sa'
FITRAH_KG_PER_PERSON = 3.0       # 1 Sa' (~3 kg)


@dataclass
class ZakatResult:
    nisab_met: bool
    zakat_due_description: str
    zakat_due_cash: float
    fiqhi_note: str


def calculate_gold_zakat(grams: float, price_per_gram: float, is_minted_coin: bool = True) -> ZakatResult:
    """Calculate Zakat on Gold (2.5% = 1/40 once Nisab is met for 1 lunar year)."""
    if not is_minted_coin:
        return ZakatResult(
            nisab_met=False,
            zakat_due_description="0 g (Not minted currency)",
            zakat_due_cash=0.0,
            fiqhi_note="In Shia Ithna Ashari fiqh, Zakat on gold/silver applies strictly to minted currency coins (Sikkah), not jewelry/bullion (which fall under Khums if unused).",
        )
    if grams < GOLD_NISAB_TIER1_GRAMS:
        return ZakatResult(
            nisab_met=False,
            zakat_due_description=f"Below Nisab ({GOLD_NISAB_TIER1_GRAMS}g)",
            zakat_due_cash=0.0,
            fiqhi_note=f"Minimum Nisab is 15 Mithqal (~{GOLD_NISAB_TIER1_GRAMS}g) held for 1 lunar year (Hawl).",
        )
    due_grams = round(grams * 0.025, 4)
    due_cash = round(due_grams * price_per_gram, 2)
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=f"{due_grams:.3f} g Gold (2.5%)",
        zakat_due_cash=due_cash,
        fiqhi_note="2.5% (1/40th) obligatory after 1 full lunar year (Hawl).",
    )


def calculate_silver_zakat(grams: float, price_per_gram: float, is_minted_coin: bool = True) -> ZakatResult:
    """Calculate Zakat on Silver (2.5% = 1/40 once Nisab is met for 1 lunar year)."""
    if not is_minted_coin:
        return ZakatResult(
            nisab_met=False,
            zakat_due_description="0 g (Not minted currency)",
            zakat_due_cash=0.0,
            fiqhi_note="Zakat on silver applies strictly to minted silver coins used as currency.",
        )
    if grams < SILVER_NISAB_TIER1_GRAMS:
        return ZakatResult(
            nisab_met=False,
            zakat_due_description=f"Below Nisab ({SILVER_NISAB_TIER1_GRAMS}g)",
            zakat_due_cash=0.0,
            fiqhi_note=f"Minimum Nisab is 105 Mithqal (~{SILVER_NISAB_TIER1_GRAMS}g) held for 1 lunar year.",
        )
    due_grams = round(grams * 0.025, 4)
    due_cash = round(due_grams * price_per_gram, 2)
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=f"{due_grams:.3f} g Silver (2.5%)",
        zakat_due_cash=due_cash,
        fiqhi_note="2.5% (1/40th) obligatory after 1 full lunar year (Hawl).",
    )


def calculate_crop_zakat(
    crop_name: str, kg: float, price_per_kg: float, irrigation_type: str
) -> ZakatResult:
    """Calculate Zakat on Wheat, Barley, Dates, or Raisins (Nisab ~847 kg)."""
    if kg < CROP_NISAB_KG:
        return ZakatResult(
            nisab_met=False,
            zakat_due_description=f"Below Nisab ({CROP_NISAB_KG} kg)",
            zakat_due_cash=0.0,
            fiqhi_note=f"{crop_name} must reach 300 Sa' (~{CROP_NISAB_KG} kg) to be subject to Zakat.",
        )
    rate_map = {
        "Natural (Rain / River)": 0.10,
        "Artificial (Pumps / Wells)": 0.05,
        "Mixed (50/50)": 0.075,
    }
    rate = rate_map.get(irrigation_type, 0.10)
    due_kg = round(kg * rate, 2)
    due_cash = round(due_kg * price_per_kg, 2)
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=f"{due_kg:,.2f} kg {crop_name} ({rate*100:.1f}%)",
        zakat_due_cash=due_cash,
        fiqhi_note=f"Rate is {rate*100:.1f}% for {irrigation_type} irrigation.",
    )


def calculate_sheep_zakat(count: int, unit_price: float = 0.0) -> ZakatResult:
    """Calculate Zakat on Sheep/Goats per Shia Ithna Ashari Nisab tiers."""
    if count < 40:
        return ZakatResult(False, "0 sheep/goats (Below Nisab of 40)", 0.0, "Minimum Nisab is 40 grazing sheep/goats.")
    if count <= 120:
        due = 1
    elif count <= 200:
        due = 2
    elif count <= 300:
        due = 3
    elif count <= 400:
        due = 4
    else:
        due = 4 + (count - 400) // 100
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=f"{due} Sheep/Goat(s)",
        zakat_due_cash=round(due * unit_price, 2),
        fiqhi_note="Applies to free-grazing herds held for 1 full lunar year (Hawl).",
    )


def calculate_cow_zakat(count: int, tabi_price: float = 0.0, musinna_price: float = 0.0) -> ZakatResult:
    """Calculate Zakat on Cows/Buffaloes (30=Tabi' 2nd yr, 40=Musinna 3rd yr)."""
    if count < 30:
        return ZakatResult(False, "0 calves (Below Nisab of 30)", 0.0, "Minimum Nisab is 30 grazing cows/buffaloes.")
    # Find optimal combination of 40s and 30s minimizing remainder
    best: Tuple[int, int, int] = (count, 0, 0)  # (remainder, num_30, num_40)
    for n40 in range(count // 40 + 1):
        rem_after_40 = count - n40 * 40
        n30 = rem_after_40 // 30
        rem = rem_after_40 - n30 * 30
        if rem < best[0] or (rem == best[0] and (n30 + n40) > (best[1] + best[2])):
            best = (rem, n30, n40)
    _, n30, n40 = best
    parts = []
    if n30:
        parts.append(f"{n30} Tabi' (2nd-yr calf)")
    if n40:
        parts.append(f"{n40} Musinna (3rd-yr female calf)")
    cash = round(n30 * tabi_price + n40 * musinna_price, 2)
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=" + ".join(parts),
        zakat_due_cash=cash,
        fiqhi_note="30 cows -> 1 Tabi'; 40 cows -> 1 Musinna; 60+ uses combinations of 30s and 40s.",
    )


def calculate_camel_zakat(count: int, sheep_price: float = 0.0, camel_price: float = 0.0) -> ZakatResult:
    """Calculate Zakat on Camels per Shia Ithna Ashari Nisab tiers."""
    if count < 5:
        return ZakatResult(False, "0 (Below Nisab of 5)", 0.0, "Minimum Nisab is 5 grazing camels.")
    if count <= 9:
        return ZakatResult(True, "1 Sheep", round(sheep_price, 2), "5-9 camels: 1 sheep.")
    if count <= 14:
        return ZakatResult(True, "2 Sheep", round(2 * sheep_price, 2), "10-14 camels: 2 sheep.")
    if count <= 19:
        return ZakatResult(True, "3 Sheep", round(3 * sheep_price, 2), "15-19 camels: 3 sheep.")
    if count <= 24:
        return ZakatResult(True, "4 Sheep", round(4 * sheep_price, 2), "20-24 camels: 4 sheep.")
    if count <= 35:
        return ZakatResult(True, "1 Bint Makhad (2nd-yr camel)", round(camel_price, 2), "25-35 camels: 1 Bint Makhad.")
    if count <= 45:
        return ZakatResult(True, "1 Bint Labun (3rd-yr camel)", round(camel_price, 2), "36-45 camels: 1 Bint Labun.")
    if count <= 60:
        return ZakatResult(True, "1 Hiqqah (4th-yr camel)", round(camel_price, 2), "46-60 camels: 1 Hiqqah.")
    if count <= 75:
        return ZakatResult(True, "1 Jadha'ah (5th-yr camel)", round(camel_price, 2), "61-75 camels: 1 Jadha'ah.")
    if count <= 90:
        return ZakatResult(True, "2 Bint Labun", round(2 * camel_price, 2), "76-90 camels: 2 Bint Labun.")
    if count <= 120:
        return ZakatResult(True, "2 Hiqqah", round(2 * camel_price, 2), "91-120 camels: 2 Hiqqah.")

    # 121+: combinations of 40s (Bint Labun) and 50s (Hiqqah)
    best: Tuple[int, int, int] = (count, 0, 0)
    for n50 in range(count // 50 + 1):
        rem_after_50 = count - n50 * 50
        n40 = rem_after_50 // 40
        rem = rem_after_50 - n40 * 40
        if rem < best[0]:
            best = (rem, n40, n50)
    _, n40, n50 = best
    parts = []
    if n40:
        parts.append(f"{n40} Bint Labun")
    if n50:
        parts.append(f"{n50} Hiqqah")
    return ZakatResult(
        nisab_met=True,
        zakat_due_description=" + ".join(parts),
        zakat_due_cash=round((n40 + n50) * camel_price, 2),
        fiqhi_note="121+ camels: calculated in multiples of 40 (Bint Labun) and 50 (Hiqqah).",
    )


def calculate_fitrah_zakat(
    household_count: int,
    guests_count: int,
    staple_food: str,
    price_per_kg: float,
    payer_is_sayyid: bool,
) -> ZakatResult:
    """Calculate Zakat al-Fitrah (3 kg per person including Eid-eve guests)."""
    total_people = max(0, household_count) + max(0, guests_count)
    total_kg = round(total_people * FITRAH_KG_PER_PERSON, 2)
    total_cash = round(total_kg * max(0.0, price_per_kg), 2)
    sayyid_rule = (
        "Payer is Sayyid: may give Fitrah to either a Sayyid or Non-Sayyid poor Shia."
        if payer_is_sayyid
        else "Payer is Non-Sayyid: must give Fitrah to a Non-Sayyid poor Shia (cannot give to a Sayyid)."
    )
    return ZakatResult(
        nisab_met=total_people > 0,
        zakat_due_description=f"{total_kg:.1f} kg of {staple_food} ({total_people} people x 3 kg)",
        zakat_due_cash=total_cash,
        fiqhi_note=f"Obligatory at sunset on Eid al-Fitr eve. {sayyid_rule}",
    )
