"""End-to-end Streamlit AppTest covering auth, registration, toggles, Khums, and Zakat."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest
from db.database import Database


class TestStreamlitUI(unittest.TestCase):
    def test_full_ui_auth_khums_zakat_toggles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            temp_db = Database(Path(tmp) / "ui_test.db")
            with patch("db.database.DEFAULT_DB_PATH", Path(tmp) / "ui_test.db"):
                at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15)
                at.run()
                self.assertFalse(at.exception, f"Initial render raised: {at.exception}")

                # 1. Verify Theme toggle works on auth screen (Dark -> Light)
                at.segmented_control(key="theme_toggle_ctrl").set_value("Light").run()
                self.assertEqual(at.session_state["theme_mode"], "Light")
                self.assertFalse(at.exception)

                # 2. Register a new user
                at.text_input(key="reg_full_name").set_value("Ali Mehdi")
                at.text_input(key="reg_username").set_value("alimehdi_test")
                at.text_input(key="reg_email").set_value("ali@example.com")
                # Password fields in register form
                pw_inputs = [ti for ti in at.text_input if ti.key in ("reg_pw1", "reg_pw2")]
                for ti in pw_inputs:
                    ti.set_value("pass1234")
                # Submit Create Account form (second form on auth page)
                create_btns = [b for b in at.button if b.label == "Create Account"]
                self.assertTrue(create_btns)
                create_btns[0].click().run()
                self.assertFalse(at.exception, f"Registration raised: {at.exception}")
                self.assertIsNotNone(at.session_state["auth_user"])
                self.assertEqual(at.session_state["auth_user"]["username"], "alimehdi_test")

                # 3. Verify Khums workspace rendered in Rs.
                metric_values = [m.value for m in at.metric]
                self.assertTrue(any("Rs." in v for v in metric_values), f"Expected Rs. in metrics: {metric_values}")

                # 4. Toggle Obligation to Zakat and verify Zakat UI renders cleanly
                at.segmented_control(key="obligation_toggle_ctrl").set_value("Zakat").run()
                self.assertFalse(at.exception, f"Zakat toggle raised: {at.exception}")
                self.assertEqual(at.session_state["obligation_mode"], "Zakat")

                # 5. Toggle back to Khums and Dark theme
                at.segmented_control(key="obligation_toggle_ctrl").set_value("Khums").run()
                at.segmented_control(key="theme_toggle_ctrl").set_value("Dark").run()
                self.assertFalse(at.exception)

                # 6. Sign Out and verify login works
                at.button(key="sign_out_btn").click().run()
                self.assertIsNone(at.session_state["auth_user"])
                self.assertFalse(at.exception)

                at.text_input(key="login_ident").set_value("alimehdi_test")
                at.text_input(key="login_pw").set_value("pass1234")
                sign_in_btns = [b for b in at.button if b.label == "Sign In"]
                sign_in_btns[0].click().run()
                self.assertIsNotNone(at.session_state["auth_user"])
                self.assertEqual(at.session_state["auth_user"]["username"], "alimehdi_test")
                self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
