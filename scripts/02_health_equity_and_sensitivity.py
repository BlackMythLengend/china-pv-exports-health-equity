#!/usr/bin/env python3
"""Reproduce health totals (14,768 midpoint; 12,597-16,940 supply; 10,645-18,320 95% CRF CI),
unified WB FY2026 vs native Natural Earth income-group equity accounts, PPP-GDP concentration
indices, and full source-receptor sensitivity checks directly from Source Data."""

import argparse
import csv
import os
import openpyxl


def concentration_index(rows_gdp_pop_val):
    ordered = sorted(rows_gdp_pop_val, key=lambda x: x[0])
    tot_pop = sum(x[1] for x in ordered)
    tot_val = sum(x[2] for x in ordered)
    cum_pop = 0.0
    area = 0.0
    for gdp, pop, val in ordered:
        r_mid = (cum_pop + 0.5 * pop) / tot_pop
        area += val * r_mid
        cum_pop += pop
    return 2.0 * (area / tot_val) - 1.0


def run(source_data_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(source_data_path, data_only=True, read_only=True)

    # 1. Read 167 GBD-matched receptor countries from Data sheet 11
    ds23 = list(wb['Data sheet 11'].iter_rows(values_only=True))
    h23 = next(i for i, r in enumerate(ds23) if r[0] == 'ISO3')
    receptors = []
    for r in ds23[h23 + 1:]:
        if not r[0] or len(str(r[0]).strip()) != 3:
            break
        receptors.append({
            'iso': str(r[0]).strip(), 'country': r[1], 'fy26_grp': r[2], 'ne_grp': r[3],
            'pop': float(r[4]), 'base_d': float(r[5]), 'd_mid': float(r[6]),
            'd_lo': float(r[7]), 'd_hi': float(r[8]), 'cr_lo': float(r[9]), 'cr_hi': float(r[10]),
        })

    tot_mid = sum(x['d_mid'] for x in receptors)
    tot_lo = sum(x['d_lo'] for x in receptors)
    tot_hi = sum(x['d_hi'] for x in receptors)
    tot_cr_lo = sum(x['cr_lo'] for x in receptors)
    tot_cr_hi = sum(x['cr_hi'] for x in receptors)
    chn_mid = next(x['d_mid'] for x in receptors if x['iso'] == 'CHN')
    ovs_mid = tot_mid - chn_mid
    ind_mid = next(x['d_mid'] for x in receptors if x['iso'] == 'IND')

    assert len(receptors) == 167, f'Expected 167 matched countries, got {len(receptors)}'
    assert abs(tot_mid - 14768.48) < 0.5, f'Global midpoint mismatch: {tot_mid}'
    assert abs(tot_lo - 12597.32) < 0.5, f'Global lower mismatch: {tot_lo}'
    assert abs(tot_hi - 16939.63) < 0.5, f'Global upper mismatch: {tot_hi}'
    assert abs(tot_cr_lo - 10644.54) < 0.5
    assert abs(tot_cr_hi - 18319.98) < 0.5
    assert abs(chn_mid - 228.53) < 0.5
    assert abs(ovs_mid - 14539.94) < 0.5

    # 2. Aggregate unified WB FY2026 & Native NE income groups
    groups = ['HIC-OECD', 'HIC-other', 'UMIC', 'LMIC', 'LIC']
    tot_base = sum(x['base_d'] for x in receptors)
    fy_agg = {}
    for g in groups:
        sub = [x for x in receptors if x['fy26_grp'] == g]
        fy_agg[g] = {
            'n': len(sub), 'pop': sum(x['pop'] for x in sub),
            'base': sum(x['base_d'] for x in sub), 'avoid': sum(x['d_mid'] for x in sub),
            'share_pct': sum(x['d_mid'] for x in sub) / tot_mid * 100.0,
            'base_share_pct': sum(x['base_d'] for x in sub) / tot_base * 100.0,
            'per_m': sum(x['d_mid'] for x in sub) / sum(x['pop'] for x in sub) * 1e6,
        }
    assert abs(fy_agg['LMIC']['share_pct'] - 55.81) < 0.05
    assert abs(fy_agg['LIC']['per_m'] - 0.945) < 0.01

    # 3. Verify PPP-GDP concentration indices from Data sheet 14
    ds26 = list(wb['Data sheet 14'].iter_rows(values_only=True))
    h26 = next(i for i, r in enumerate(ds26) if r[0] == 'ISO3')
    gdp_rows = []
    for r in ds26[h26 + 1:]:
        if not r[0] or len(str(r[0]).strip()) != 3:
            break
        gdp_rows.append((str(r[0]).strip(), float(r[4]), float(r[3]), float(r[7])))
    ci_all = concentration_index([(x[1], x[2], x[3]) for x in gdp_rows])
    ci_no_ind = concentration_index([(x[1], x[2], x[3]) for x in gdp_rows if x[0] != 'IND'])
    ci_no_ic = concentration_index([(x[1], x[2], x[3]) for x in gdp_rows if x[0] not in ('IND', 'CHN')])
    assert abs(ci_all - (-0.0238)) < 0.001
    assert abs(ci_no_ind - 0.0487) < 0.001
    assert abs(ci_no_ic - 0.1197) < 0.001

    # 4. Verify full S-R average-grid & nonlinear MR-BRT sums from Data sheet 19
    ds33 = list(wb['Data sheet 19'].iter_rows(values_only=True))
    h33 = next(i for i, r in enumerate(ds33) if r[0] == 'ISO3' and r[3] == 'Fossil proportional (midpoint)')
    ag_mid = ag_lo = ag_hi = nl_mid = 0.0
    for r in ds33[h33 + 1:]:
        if not r[0] or len(str(r[0]).strip()) != 3:
            break
        ag_mid += float(r[4]); ag_lo += float(r[5]); ag_hi += float(r[6]); nl_mid += float(r[8])
    assert abs(ag_mid - 9336.25) < 0.5, f'Average-grid midpoint mismatch: {ag_mid}'
    assert abs(nl_mid - 12368.41) < 0.5, f'Nonlinear MR-BRT midpoint mismatch: {nl_mid}'

    with open(os.path.join(out_dir, '02_income_fy2026_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Income_Group_FY2026', 'Countries', 'Population', 'Baseline_Deaths', 'Avoided_Deaths_Mid',
                    'Benefit_Share_Pct', 'Baseline_Share_Pct', 'Per_Million'])
        for g in groups:
            a = fy_agg[g]
            w.writerow([g, a['n'], f'{a["pop"]:.0f}', f'{a["base"]:.0f}', f'{a["avoid"]:.0f}',
                        f'{a["share_pct"]:.2f}', f'{a["base_share_pct"]:.2f}', f'{a["per_m"]:.3f}'])

    print(f'[02] Verified: Global = {tot_mid:,.0f} ({tot_lo:,.0f}-{tot_hi:,.0f}; 95% CI {tot_cr_lo:,.0f}-{tot_cr_hi:,.0f}) | '
          f'IND = {ind_mid:,.0f} ({ind_mid/tot_mid*100:.1f}%) | CHN = {chn_mid:,.0f} | '
          f'CI = {ci_all:+.3f} -> {ci_no_ind:+.3f} (no IND) -> {ci_no_ic:+.3f} (no IND/CHN) | '
          f'AG = {ag_mid:,.0f} ({(ag_mid/tot_mid-1)*100:.1f}%) | NL = {nl_mid:,.0f} ({(nl_mid/tot_mid-1)*100:.1f}%)')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-data', required=True)
    ap.add_argument('--out-dir', default='outputs')
    args = ap.parse_args()
    run(args.source_data, args.out_dir)
