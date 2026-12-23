"""Unit tests for Rukum Sharia engines and SQLite database."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.auth import hash_password, validate_registration_input, verify_password
from core.fiqh_tools import (
    calculate_dastgardan_schedule,
    calculate_first_time_catchup,
    evaluate_mixed_wealth_ruling,
    generate_annual_statement_html,
)
from core.khums_engine import KHUMS_CATEGORIES, calculate_khums_summary
from core.maraji import MARAJI_LIST, get_marja
from core.zakat_engine import (
    calculate_camel_zakat,
    calculate_cow_zakat,
    calculate_crop_zakat,
    calculate_fitrah_zakat,
    calculate_gold_zakat,
    calculate_sheep_zakat,
    calculate_silver_zakat,
)
from db.database import Database


class TestMaraji(unittest.TestCase):
    def test_maraji_count_and_sistani(self) -> None:
        self.assertEqual(len(MARAJI_LIST), 11)
        sistani = get_marja("sistani")
        self.assertEqual(sistani.short_name, "Ayatullah Sistani")
        self.assertTrue(sistani.gifts_taxable)
        khamenei = get_marja("khamenei")
        self.assertFalse(khamenei.gifts_taxable)


class TestKhumsEngine(unittest.TestCase):
    def test_sistani_vs_khamenei_gifts_and_sahm_split(self) -> None:
        items = [
            {
                "id": 1,
                "title": "Cash Savings",
                "khums_category": KHUMS_CATEGORIES[0],
                "subcategory": "Cash & Bank Savings",
                "item_nature": "Asset",
                "amount": 10000.0,
                "cleared_principal": 2000.0,
                "acquired_via": "Earned Income",
            },
            {
                "id": 2,
                "title": "Eid Gift Saved",
                "khums_category": KHUMS_CATEGORIES[0],
                "subcategory": "Gifts (Hadiyya)",
                "item_nature": "Asset",
                "amount": 1000.0,
                "cleared_principal": 0.0,
                "acquired_via": "Gift (Hadiyya)",
            },
            {
                "id": 3,
                "title": "Wife Mahr",
                "khums_category": KHUMS_CATEGORIES[0],
                "subcategory": "Dowry (Mahr)",
                "item_nature": "Asset",
                "amount": 5000.0,
                "acquired_via": "Dowry (Mahr)",
            },
            {
                "id": 4,
                "title": "Living Debt",
                "khums_category": KHUMS_CATEGORIES[0],
                "subcategory": "Living Expenses / Eligible Debt Deduction",
                "item_nature": "Deduction",
                "amount": 1000.0,
            },
        ]
        payments = [{"portion": "Sahm al-Imam", "amount": 500.0}]

        s_sistani = calculate_khums_summary(items, payments, "sistani", carryover_capital=0.0)
        # Taxable: (10000 - 2000) + 1000 - 1000 = 8000 -> 20% = 1600 (800 Imam, 800 Sadat)
        self.assertEqual(s_sistani.total_khumsable_base, 8000.0)
        self.assertEqual(s_sistani.total_khums_due, 1600.0)
        self.assertEqual(s_sistani.sahm_imam_due, 800.0)
        self.assertEqual(s_sistani.sahm_sadat_due, 800.0)
        self.assertEqual(s_sistani.remaining_sahm_imam, 300.0)
        self.assertEqual(s_sistani.remaining_balance, 1100.0)

        s_khamenei = calculate_khums_summary(items, payments, "khamenei", carryover_capital=0.0)
        # Gift exempt under Khamenei: (10000 - 2000) - 1000 = 7000 -> 20% = 1400
        self.assertEqual(s_khamenei.total_khumsable_base, 7000.0)
        self.assertEqual(s_khamenei.total_khums_due, 1400.0)

    def test_mining_extraction_cost(self) -> None:
        items = [
            {
                "id": 10,
                "title": "Silver Mine",
                "khums_category": KHUMS_CATEGORIES[1],
                "subcategory": KHUMS_CATEGORIES[1],
                "item_nature": "Asset",
                "amount": 5000.0,
                "extraction_cost": 1500.0,
            }
        ]
        s = calculate_khums_summary(items, [], "sistani")
        self.assertEqual(s.special_categories_khumsable, 3500.0)
        self.assertEqual(s.total_khums_due, 700.0)


class TestZakatEngine(unittest.TestCase):
    def test_gold_and_silver(self) -> None:
        g_below = calculate_gold_zakat(50.0, 80.0, True)
        self.assertFalse(g_below.nisab_met)
        g_above = calculate_gold_zakat(100.0, 80.0, True)
        self.assertTrue(g_above.nisab_met)
        self.assertEqual(g_above.zakat_due_cash, 200.0)  # 2.5g * 80
        g_jewelry = calculate_gold_zakat(100.0, 80.0, False)
        self.assertFalse(g_jewelry.nisab_met)

        s_above = calculate_silver_zakat(400.0, 1.0, True)
        self.assertTrue(s_above.nisab_met)
        self.assertEqual(s_above.zakat_due_cash, 10.0)

    def test_crops_and_livestock(self) -> None:
        c = calculate_crop_zakat("Wheat", 1000.0, 2.0, "Natural (Rain / River)")
        self.assertTrue(c.nisab_met)
        self.assertEqual(c.zakat_due_cash, 200.0)

        c_art = calculate_crop_zakat("Dates", 1000.0, 2.0, "Artificial (Pumps / Wells)")
        self.assertEqual(c_art.zakat_due_cash, 100.0)

        sh = calculate_sheep_zakat(125, 100.0)
        self.assertTrue(sh.nisab_met)
        self.assertEqual(sh.zakat_due_cash, 200.0)

        cw = calculate_cow_zakat(70, 500.0, 700.0)
        self.assertTrue(cw.nisab_met)
        self.assertEqual(cw.zakat_due_cash, 1200.0)  # 1 Tabi' (30) + 1 Musinna (40)

        cm = calculate_camel_zakat(12, 100.0, 1000.0)
        self.assertTrue(cm.nisab_met)
        self.assertEqual(cm.zakat_due_cash, 200.0)

    def test_fitrah(self) -> None:
        f = calculate_fitrah_zakat(4, 1, "Rice", 3.0, False)
        self.assertTrue(f.nisab_met)
        self.assertEqual(f.zakat_due_cash, 45.0)  # 5 * 3kg * 3.0


class TestDatabase(unittest.TestCase):
    def test_sqlite_crud_and_user_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "test.db")
            u1 = db.register_user("userone", "u1@example.com", "User One", "secret123")
            u2 = db.register_user("usertwo", "u2@example.com", "User Two", "secret456")

            with self.assertRaises(ValueError):
                db.register_user("userone", "other@example.com", "Dup", "secret123")

            self.assertIsNotNone(db.authenticate_user("userone", "secret123"))
            self.assertIsNotNone(db.authenticate_user("u1@example.com", "secret123"))
            self.assertIsNone(db.authenticate_user("userone", "wrongpass"))

            self.assertTrue(db.update_user_password(u1["id"], "secret123", "newpass123"))
            self.assertIsNotNone(db.authenticate_user("userone", "newpass123"))

            p1 = db.list_profiles(user_id=u1["id"])
            p2 = db.list_profiles(user_id=u2["id"])
            self.assertEqual(len(p1), 1)
            self.assertEqual(len(p2), 1)
            self.assertNotEqual(p1[0]["id"], p2[0]["id"])
            self.assertEqual(p1[0]["currency"], "Rs.")

            pid = p1[0]["id"]
            years = db.list_khums_years(pid)
            self.assertEqual(len(years), 1)
            yid = years[0]["id"]

            iid = db.add_khums_item(
                khums_year_id=yid,
                khums_category=KHUMS_CATEGORIES[0],
                subcategory="Cash & Bank Savings",
                title="Bank Checking",
                amount=2500.0,
            )
            self.assertGreater(iid, 0)
            db.update_khums_item(
                item_id=iid,
                subcategory="Cash & Bank Savings",
                title="Bank Checking Updated",
                amount=5000.0,
                cleared_principal=1000.0,
                item_nature="Asset",
                acquired_via="Earned Income",
                is_commercial=False,
                is_used_for_living=False,
                is_locked_retirement=False,
            )
            items = db.list_khums_items(yid)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "Bank Checking Updated")
            self.assertEqual(items[0]["amount"], 5000.0)
            db.delete_khums_item(iid)
            self.assertEqual(len(db.list_khums_items(yid)), 0)


class TestAuthHelpers(unittest.TestCase):
    def test_hash_and_validation(self) -> None:
        h, s = hash_password("mypassword")
        self.assertTrue(verify_password("mypassword", h, s))
        self.assertFalse(verify_password("other", h, s))
        self.assertIsNotNone(validate_registration_input("ab", "a@b.com", "Name", "123456", "123456"))
        self.assertIsNotNone(validate_registration_input("validuser", "badmail", "Name", "123456", "123456"))
        self.assertIsNotNone(validate_registration_input("validuser", "a@b.com", "Name", "123456", "654321"))
        self.assertIsNone(validate_registration_input("validuser", "a@b.com", "Ali Mehdi", "123456", "123456"))


class TestFiqhTools(unittest.TestCase):
    def test_mixed_wealth_and_dastgardan_and_catchup_and_html(self) -> None:
        r_khums = evaluate_mixed_wealth_ruling(False, False, 10000.0, 0.0)
        self.assertEqual(r_khums.khums_due, 2000.0)
        r_radd = evaluate_mixed_wealth_ruling(True, False, 10000.0, 1500.0)
        self.assertEqual(r_radd.radd_al_mazalim_due, 1500.0)
        r_owner = evaluate_mixed_wealth_ruling(True, True, 10000.0, 800.0)
        self.assertEqual(r_owner.return_to_owner_due, 800.0)

        dg = calculate_dastgardan_schedule(12000.0, 2000.0, 10)
        self.assertEqual(dg["financed_balance"], 10000.0)
        self.assertEqual(dg["monthly_installment"], 1000.0)
        self.assertEqual(dg["monthly_sahm_imam"], 500.0)

        cu_ess = calculate_first_time_catchup(50000.0, 90000.0, True, True)
        self.assertEqual(cu_ess["khums_due"], 10000.0)
        cu_surplus = calculate_first_time_catchup(50000.0, 90000.0, False, True)
        self.assertEqual(cu_surplus["khums_due"], 18000.0)

        summary = calculate_khums_summary([], [], "sistani")
        html_out = generate_annual_statement_html(
            user={"full_name": "Ali Mehdi", "username": "alimehdi19"},
            profile={"name": "Primary", "currency": "Rs."},
            active_year={"year_label": "2026", "start_date": "2026-01-01", "end_date": "2026-12-31"},
            summary=summary,
            zakat_records=[],
            zakat_payments=[],
        )
        self.assertIn("Annual Khums & Zakat Statement", html_out)
        self.assertIn("Rs.", html_out)


if __name__ == "__main__":
    unittest.main()
