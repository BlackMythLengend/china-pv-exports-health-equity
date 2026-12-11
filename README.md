# China's Solar Photovoltaic Exports Deliver Substantial Yet Unequal Global Health Benefits

Reproducible analysis, sensitivity verification, economic valuation, fixed-capacity deployment reallocation counterfactual, and figure-reproduction code accompanying the *Nature Communications* manuscript *"China’s solar photovoltaic exports deliver substantial yet unequal global health benefits"*.

## Overview

This repository provides self-contained Python scripts that reproduce the main results, unified World Bank fiscal year 2026 (FY2026) and native Natural Earth income-group equity accounts, full source–receptor sensitivity checks (average-grid, nonlinear MR-BRT, Pakistan S1a–S3b, 34-market installations, outlier screening, domestic fossil cap), cessation-lag economic valuations, deployment reallocation counterfactuals, and publication-grade figures directly from the published Source Data workbook (`Source_Data.xlsx`).

Upstream global PM₂.₅-attributable mortality assessment code (`PM2.5-attr-mort`) is archived at [https://github.com/evanliu3594/PM2.5-attr-mort/](https://github.com/evanliu3594/PM2.5-attr-mort/), and the underlying 2° × 2.5° GEOS-Chem adjoint source–receptor matrix follows Nawaz & Henze (*Nature Communications*, 2026, doi:10.1038/s41467-026-68827-0).

## Repository Structure

```text
china-pv-exports-health-equity/
├── README.md
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── data/
│   └── README.md
├── scripts/
│   ├── 01_supply_and_emissions.py
│   ├── 02_health_equity_and_sensitivity.py
│   ├── 03_valuation_and_manufacturing.py
│   ├── 04_deployment_reallocation_counterfactual.py
│   ├── 05_plot_core_figures.py
│   └── run_all.py
└── outputs/
    └── .gitkeep
```

## Quick Start

1. **Install dependencies** (Python 3.9+ recommended):
   ```bash
   pip install -r requirements.txt
   ```
2. **Place the published Source Data workbook** (`ZZH_Sourcedata_261209_NC最终投稿版.xlsx` renamed or passed as `--source-data`) in `data/Source_Data.xlsx` (see `data/README.md`).
3. **Run the complete reproduction & assertion pipeline**:
   ```bash
   python scripts/run_all.py --source-data data/Source_Data.xlsx
   ```
   All reproduced CSV summaries and 400-DPI PNG figures are written to `outputs/`.

## Reproduced Core Benchmarks (Final Submission Edition)

| Module | Script | Headline Metrics Verified |
| --- | --- | --- |
| Supply & emissions | `01_supply_and_emissions.py` | 102.13 GW attributed capacity (144 overseas markets); 148.26 TWh yr⁻¹; 53.74 / 110.03 Mt CO₂e; 218.89 / 382.95 Gg SO₂; 118.86 / 214.51 Gg NOₓ; screened SSA primary PM₂.₅ intensity (121–171 vs 913.2 mg kWh⁻¹); Pakistan S1a–S3b precursors |
| Health, equity & sensitivity | `02_health_equity_and_sensitivity.py` | 14,768 avoided premature deaths (95% CI 10,645–18,320; 14,540 overseas + 229 China; 167 GBD-matched countries; supply-attribution sensitivity 12,597–16,940); unified WB FY2026 LMIC 55.81% (India 34.12%) and LIC 0.59% local / 0.95 per million / 93.2% external spillover; native NE cross-check (LIC 1.05/M); PPP-GDP concentration index −0.024 → +0.049 (excl. India) → +0.120 (excl. India & China); full S-R average-grid (9,336; −36.8%), nonlinear MR-BRT (12,368; −16.3%), fossil cap (14,706), outlier median (13,681), 34-market (+2,632 to 17,400), Pakistan S1a–S3b (+4,786 to +17,757) |
| Valuation & manufacturing | `03_valuation_and_manufacturing.py` | Manufacturing CO₂ (35.02 Mt; payback 0.66 / 0.32 yr); climate PV (US$284/kW) + overseas health (US$142/kW steady; US$129/kW 20-yr lag PV; US$42.7/kW year-1 realized); combined US$426 / 413 / 327 per kW vs US$116/kW module export value (3.68× / 3.56× / 2.82×); break-even VSL US$0.81 / 0.90 / 0.97 / 1.29M (30-yr US$43,648); 14-market LCOE BCR 1.45 (India 5.44) |
| Reallocation counterfactual | `04_deployment_reallocation_counterfactual.py` | Fixed 102.13 GW reallocation (5%, 10%, 20% shift from 16 low-return markets <50 deaths GW⁻¹, 49.73 GW; 11 flagged outlier grids excluded) across efficiency (+20.5% to +62.4%), efficiency excl. India (+20.5% to +49.7%), 50/50 hybrid (+15.3% to +48.2%; LIC 2.2–9.0×), and equity-targeted (+8.7% to +13.5%; LIC 8.1–10.3×) regimes |
| Core figures | `05_plot_core_figures.py` | Publication-grade 400-DPI reproduction of Figure 4 (unified FY2026 income groups), Figure 5 (bilateral flows), Figure 6 (valuation & manufacturing), and Supplementary Figure 21 (full S-R sensitivities & reallocation) |

## License

Released under the MIT License (see `LICENSE`).
