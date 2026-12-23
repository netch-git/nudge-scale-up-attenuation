# Macro Open Data Linkage Specification

This document records the exact public open-data endpoints, variable definitions, country-code mappings, and lag-matching rules enforced by `src/03_fetch_benchmark_and_macro.py` and `src/04_prepare_integrated_dataset.py` (per `GEMINI.md` Section 2).

---

## 1. Eurostat: Households Energy Consumption — Quantities (`nrg_d_hhq`)

- **DOI**: [`10.2908/nrg_d_hhq`](https://doi.org/10.2908/nrg_d_hhq)
- **Data Browser**: `https://ec.europa.eu/eurostat/databrowser/product/view/nrg_d_hhq`
- **REST Dissemination API (JSON-stat 2.0)**:
  `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_d_hhq`
- **Dimensions verified live (`2026-12-23`)**: `freq`, `nrg_bal`, `siec`, `unit`, `geo`, `time`
- **Query filter**: `unit=TJ`, `sinceTimePeriod=2008`, sliced across:
  - `nrg_bal`:
    - `FC_OTH_HH_E` — Total household final energy use
    - `FC_OTH_HH_E_SH` — Space heating
    - `FC_OTH_HH_E_WH` — Water heating
    - `FC_OTH_HH_E_LE` — Lighting and electrical appliances
  - `siec` (retrieved for `nrg_bal=FC_OTH_HH_E`):
    - `TOTAL` — Total fuels
    - `SFF_P1000_S2000` — Solid fossil fuels, peat, peat products, oil shale, oil sands
    - `G3000` — Natural gas
    - `O4000` — Oil and petroleum products
    - `RA000` — Renewables and biofuels
    - `E7000` — Electricity
    - `H8000` — Derived heat
- **Derived Country-Year Features**:
  - `eurostat_hh_total_tj` = `FC_OTH_HH_E` (`TOTAL`)
  - `eurostat_space_heating_share` = `FC_OTH_HH_E_SH (TOTAL) / FC_OTH_HH_E (TOTAL)`
  - `eurostat_water_heating_share` = `FC_OTH_HH_E_WH (TOTAL) / FC_OTH_HH_E (TOTAL)`
  - `eurostat_appliances_lighting_share` = `FC_OTH_HH_E_LE (TOTAL) / FC_OTH_HH_E (TOTAL)`
  - `eurostat_fossil_share` = `(SFF_P1000_S2000 + G3000 + O4000) / TOTAL`
  - `eurostat_elec_share` = `E7000 / TOTAL`
  - `eurostat_renewable_share` = `RA000 / TOTAL`
- **Eurostat `geo` Code Exceptions Mapped to ISO 3166-1 Alpha-3**:
  - `EL` -> `GRC` (Greece)
  - `UK` -> `GBR` (United Kingdom)
  - `XK` -> `XKX` (Kosovo)
  - Aggregate codes (`EU27_2020`, `EA20`, etc.) are excluded during country-level merges.

---

## 2. World Bank: World Development Indicators (WDI API v2)

- **API Endpoint**: `https://api.worldbank.org/v2/country/all/indicator/{CODE}?date=2008:2025&format=json&per_page=20000`
- **Documentation**: `https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation`
- **Indicators Retrieved**:
  | Local Column | WDI Code | Definition |
  | :--- | :--- | :--- |
  | `wdi_gdp_ppp_pc` | `NY.GDP.PCAP.PP.KD` | GDP per capita, PPP (constant 2021 international $) |
  | `wdi_elec_kwh_pc` | `EG.USE.ELEC.KH.PC` | Electric power consumption (kWh per capita) |
  | `wdi_fossil_share_pct` | `EG.USE.COMM.FO.ZS` | Fossil fuel energy consumption (% of total) |
  | `wdi_renewable_share_pct` | `EG.FEC.RNEW.ZS` | Renewable energy consumption (% of total final energy consumption) |
  | `wdi_energy_intensity` | `EG.EGY.PRIM.PP.KD` | Energy intensity level of primary energy (MJ/$2021 PPP GDP) |
- **Derived Log Transforms** (for meta-regression linearity):
  - `wdi_gdp_ppp_pc_log` = `log(wdi_gdp_ppp_pc)`
  - `wdi_elec_kwh_pc_log` = `log(wdi_elec_kwh_pc)`

---

## 3. Study-to-Panel Merge & Lag Rules

- **Primary Key**: `(iso3_country_code, data_collection_year)`.
- **Year Assignment**:
  - For 2022–2026 extension studies, `data_collection_year` is extracted directly from each paper.
  - For benchmark records (Mertens et al., 2022) where only publication year is recorded, `data_collection_year` is approximated as `pub_year - 1` and flagged with `year_imputed = 1`.
- **Fallback Lag Specification**:
  - When exact year `t` is missing for a given indicator (e.g., 2025–2026 trials occurring after latest official Eurostat release `2024`), the script matches the most recent prior observation in `[t - 1, t - 2]` and logs the exact lag applied (`macro_lag_years` ∈ `{0, 1, 2}`).
  - Multi-country (`MULTI`) or unspecified-country studies receive `NA` for macro moderators and are retained in RQ1/RQ2 models while excluded only from RQ3 macro meta-regressions (complete-case per moderator).
- **Post-2022 Energy Crisis Indicator**:
  - `post_2022_energy_crisis = 1` if `data_collection_year >= 2022`, else `0`.
- **Auditability**:
  - Retrieval timestamp (UTC), API row counts, distinct ISO3 country counts, year span, and per-indicator non-missing % are written automatically to `audited_outputs/tables/macro_panel_coverage.csv`.
