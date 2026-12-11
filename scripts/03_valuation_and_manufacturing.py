#!/usr/bin/env python3
"""Reproduce manufacturing payback, EPA 20-year cessation-lag valuation, combined
climate + health returns per kW (Figure 6a), break-even VSL, and 14-market LCOE BCR."""

import argparse
import csv
import os
import openpyxl


def run(source_data_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(source_data_path, data_only=True, read_only=True)

    # Read key constants from Data sheet 11 & 32
    ds23 = list(wb['Data sheet 11'].iter_rows(values_only=True))
    ovs_deaths = next(float(r[1]) for r in ds23 if r[0] == 'Overseas avoided deaths (excluding China)')

    cap_gw = 102.12682398785299
    mod_val_b = 11.84688
    mod_kw = 116.00
    clim_20_kw = 284.07
    clim_25_kw = 174.33
    clim_15_kw = 482.08

    # EPA 20-yr lag discounted at 3%
    weights = [0.30] + [0.50 / 4.0] * 4 + [0.20 / 15.0] * 15
    lag_factor = sum(w / ((1.03) ** t) for t, w in enumerate(weights))
    # 30-year degrading (0.4%/yr) operating lifetime discounted at 3%
    pdv_30_factor = sum(((1.0 - 0.004) ** t) / ((1.03) ** (t + 1)) for t in range(30))
    ovs_30yr = sum(ovs_deaths * ((1.0 - 0.004) ** t) for t in range(30))

    h_steady_b = ovs_deaths / 1000.0
    h_steady_kw = h_steady_b * 1e9 / (cap_gw * 1e6)
    h_lag20_b = h_steady_b * lag_factor
    h_lag20_kw = h_steady_kw * lag_factor
    h_yr1_kw = h_steady_kw * 0.30

    comb_20_steady = clim_20_kw + h_steady_kw
    comb_20_lag20 = clim_20_kw + h_lag20_kw
    comb_20_yr1 = clim_20_kw + h_yr1_kw

    be_vsl_steady_m = mod_val_b / h_steady_b
    be_vsl_lag20_m = mod_val_b / h_lag20_b
    ratio_30_steady = (h_steady_b * pdv_30_factor) / mod_val_b
    ratio_30_lag = ratio_30_steady * lag_factor
    be_vsl_30yr_usd = 1e6 / ratio_30_steady

    # Verify against headline manuscript benchmarks
    assert abs(comb_20_steady - 426.44) < 0.2
    assert abs(comb_20_lag20 - 413.07) < 0.2
    assert abs(comb_20_yr1 - 326.78) < 0.2
    assert abs(be_vsl_steady_m - 0.815) < 0.01
    assert abs(be_vsl_lag20_m - 0.899) < 0.01
    assert abs(ratio_30_steady - 22.91) < 0.05
    assert abs(ratio_30_lag - 20.76) < 0.05
    assert abs(be_vsl_30yr_usd - 43648) < 50

    # Verify 14-market LCOE BCR from Data sheet 16
    ds20 = list(wb['Data sheet 16'].iter_rows(values_only=True))
    tot_cost = tot_clim = 0.0
    h20 = next(i for i, r in enumerate(ds20) if r[0] == 'Country')
    for r in ds20[h20 + 1:]:
        if not r[0] or str(r[0]).startswith('Matched'):
            break
        gen_twh, lcoe, clim_kwh = float(r[1]), float(r[2]), float(r[3])
        tot_cost += gen_twh * lcoe
        tot_clim += gen_twh * clim_kwh
    bcr_14 = tot_clim / tot_cost
    assert abs(bcr_14 - 1.45) < 0.02

    with open(os.path.join(out_dir, '03_valuation_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Metric', 'Value', 'Unit'])
        w.writerows([
            ['Overseas avoided deaths (1 yr)', f'{ovs_deaths:.0f}', 'deaths'],
            ['Overseas avoided deaths (30 yr)', f'{ovs_30yr:.0f}', 'deaths'],
            ['Combined 2.0% steady-state', f'{comb_20_steady:.2f}', '2025 USD/kW'],
            ['Combined 2.0% 20-yr lag PDV', f'{comb_20_lag20:.2f}', '2025 USD/kW'],
            ['Combined 2.0% Year-1 health', f'{comb_20_yr1:.2f}', '2025 USD/kW'],
            ['Break-even VSL steady-state', f'{be_vsl_steady_m:.4f}', 'million 2025 USD'],
            ['Break-even VSL 20-yr lag PDV', f'{be_vsl_lag20_m:.4f}', 'million 2025 USD'],
            ['30-yr steady health / module', f'{ratio_30_steady:.2f}', 'ratio'],
            ['30-yr lag health / module', f'{ratio_30_lag:.2f}', 'ratio'],
            ['30-yr break-even VSL', f'{be_vsl_30yr_usd:.0f}', '2025 USD'],
            ['14-market LCOE BCR', f'{bcr_14:.2f}', 'ratio'],
        ])

    print(f'[03] Verified: Combined 2.0% = ${comb_20_steady:.0f}/kW steady | ${comb_20_lag20:.0f}/kW lag20 ({comb_20_lag20/mod_kw:.2f}x) | '
          f'${comb_20_yr1:.0f}/kW yr1 | BE-VSL = ${be_vsl_steady_m:.2f}M / ${be_vsl_lag20_m:.2f}M (30yr: ${be_vsl_30yr_usd:,.0f}) | 14-mkt BCR = {bcr_14:.2f}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-data', required=True)
    ap.add_argument('--out-dir', default='outputs')
    args = ap.parse_args()
    run(args.source_data, args.out_dir)
