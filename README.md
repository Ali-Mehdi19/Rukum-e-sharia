# Rukum Sharia

A complete Shia Ithna Ashari (Ja'fari) Khums and Zakat web platform built with **Streamlit**, **Python**, and **SQLite**.

## Features

- **Two Top-Level Toggles**:
  - **Obligation Mode**: `Khums` / `Zakat`
  - **Theme Mode**: `Dark` (default) / `Light`
- **11 Shia Ithna Ashari Maraji Ruleset**:
  - Ayatullah al-Uzma Sayyid Ali al-Sistani
  - Ayatullah al-Uzma Sayyid Ali Khamenei
  - Ayatullah al-Uzma Hossein Wahid Khorasani
  - Ayatullah al-Uzma Naser Makarem Shirazi
  - Ayatullah al-Uzma Mohammad Ishaq al-Fayyad
  - Ayatullah al-Uzma Bashir Hussain al-Najafi
  - Ayatullah al-Uzma Sayyid Musa Shubayri Zanjani
  - Ayatullah al-Uzma Hossein Nouri Hamedani
  - Ayatullah al-Uzma Abdollah Javadi Amoli
  - Ayatullah al-Uzma Sayyid Sadiq al-Shirazi
  - Ayatullah al-Uzma Sayyid Mohammad Saeed al-Hakim
- **Comprehensive Khums Engine**:
  - All 7 classical Khums categories (*Arbah al-Makasib*, *Ma'adin*, *Kanz*, *Ghaws*, Mixed Halal/Haram, *Ghana'im*, Dhimmi Land)
  - Full asset/liability ledger with *Ra's al-Mal* (cleared capital carryover), *Mahr* (dowry), inheritance, gifts, retirement/pension, commercial vs personal-use appreciation, and living debts
  - Automatic 50/50 split into **Sahm al-Imam** and **Sahm al-Sadat**, Wakil receipt tracking, CSV export, and live 11-Maraji comparison
- **Shia Ithna Ashari Zakat Engine**:
  - All 9 classical Zakat al-Mal items (Minted Gold/Silver, Wheat, Barley, Dates, Raisins, Sheep/Goats, Cows/Buffaloes, Camels)
  - Zakat al-Fitrah (3 kg per person + Eid-eve guests, Sayyid/Non-Sayyid validation)
  - Disbursement ledger across the 8 Quranic *Masarif* (Surah 9:60)
- **Persistent SQLite Storage**:
  - Stored locally in `rukum_sharia.db` with multi-profile and multi-year support.

## Run Locally

```bash
cd D:\JOBS\rukum-sharia
pip install -r requirements.txt
streamlit run app.py
```
