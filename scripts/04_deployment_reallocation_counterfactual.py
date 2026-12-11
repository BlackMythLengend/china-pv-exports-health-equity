#!/usr/bin/env python3
"""Reproduce the fixed-capacity (102.13 GW) deployment reallocation counterfactual
from Data sheets 11 and 15, verifying efficiency, hybrid 50/50, and equity-targeted
rules (Supplementary Figure 13d and Data sheet 19)."""

import argparse
import csv
import os
import openpyxl

EXCLUDE_OUTLIERS = {'AFG', 'CHE', 'CRI', 'FIN', 'KGZ', 'KHM', 'LBN', 'NAM', 'SLE', 'SWE', 'URY'}


def allocate_greedy(shift_gw, candidates):
    rem = shift_gw
    added_deaths = 0.0
    lic_add = 0.0
    low_acc_add = 0.0
    for c in candidates:
        if rem <= 1e-12:
            break
        take = min(rem, c['cap_room'])
        if take <= 0:
            continue
        gain = take * c['per_gw']
        added_deaths += gain
        if c['fy26'] == 'LIC':
            lic_add += gain
        if c['elec_acc'] < 90.0:
            low_acc_add += gain
        rem -= take
    return added_deaths, lic_add, low_acc_add


def run(source_data_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(source_data_path, data_only=True, read_only=True)

    # 1. Load electricity access and population from Data sheet 15
    ds19 = list(wb['Data sheet 15'].iter_rows(values_only=True))
    h19 = next(i for i, r in enumerate(ds19) if r[0] == 'ISO3')
    elec_acc = {}
    pop19 = {}
    for r in ds19[h19 + 1:]:
        if r[0] and len(str(r[0]).strip()) == 3:
            iso = str(r[0]).strip()
            if r[4] is not None:
                pop19[iso] = float(r[4])
            if r[5] is not None:
                elec_acc[iso] = float(r[5])

    # 2. Load global midpoint deaths, country populations, and deployment per-GW yields from Data sheet 11
    ds23 = list(wb['Data sheet 11'].iter_rows(values_only=True))
    g_mid = next(float(r[1]) for r in ds23 if r[0] == 'Central avoided deaths (midpoint supply attribution)')
    h_nat = next(i for i, r in enumerate(ds23) if r[0] == 'ISO3' and r[4] == 'Population')
    for r in ds23[h_nat + 1:]:
        if not r[0] or len(str(r[0]).strip()) != 3:
            break
        if r[4] is not None:
            pop19[str(r[0]).strip()] = float(r[4])
    h_dep = next(i for i, r in enumerate(ds23) if r[0] == 'ISO3' and r[5] == 'Linked deployment avoided deaths')

    markets = []
    for r in ds23[h_dep + 1:]:
        if not r[0] or len(str(r[0]).strip()) != 3:
            break
        iso = str(r[0]).strip()
        cap_gw = float(r[7]) if r[7] is not None else 0.0
        dep_d = float(r[9]) if r[9] is not None else float(r[5])
        per_gw = float(r[8]) if r[8] is not None else 0.0
        pop = pop19.get(iso, 0.0)
        markets.append({
            'iso': iso, 'country': r[1], 'fy26': r[2],
            'cap_gw': cap_gw, 'dep_d': dep_d, 'per_gw': per_gw,
            'pop': pop, 'elec_acc': elec_acc.get(iso, 100.0),
            'cap_room': min(5.0, 0.20 * (pop / 1e7)) if pop > 0 else 0.0,
        })

    donors = [m for m in markets if m['cap_gw'] >= 0.5 and m['per_gw'] < 50.0]
    donor_cap = sum(m['cap_gw'] for m in donors)
    donor_deaths = sum(m['dep_d'] for m in donors)
    donor_rate = donor_deaths / donor_cap
    base_lic_dep = sum(m['dep_d'] for m in markets if m['fy26'] == 'LIC')

    eligible = sorted([m for m in markets if m['iso'] not in EXCLUDE_OUTLIERS and m['cap_room'] > 0 and m['per_gw'] > 0],
                      key=lambda x: x['per_gw'], reverse=True)
    eligible_no_ind = [m for m in eligible if m['iso'] != 'IND']
    eligible_eq = [m for m in eligible if (m['fy26'] == 'LIC' or m['elec_acc'] < 90.0)]

    assert len(donors) == 16, f'Expected 16 donors, got {len(donors)}'
    assert abs(donor_cap - 49.73) < 0.05

    results = []
    for pct in (0.05, 0.10, 0.20):
        shift = donor_cap * pct
        lost = shift * donor_rate
        for rule in ('eff', 'eff_no_ind', 'hybrid50', 'equity_lic'):
            if rule == 'eff':
                add_d, lic_g, la_g = allocate_greedy(shift, eligible)
            elif rule == 'eff_no_ind':
                add_d, lic_g, la_g = allocate_greedy(shift, eligible_no_ind)
            elif rule == 'equity_lic':
                add_d, lic_g, la_g = allocate_greedy(shift, eligible_eq)
            else:
                a1, l1, la1 = allocate_greedy(0.5 * shift, eligible_eq)
                a2, l2, la2 = allocate_greedy(0.5 * shift, eligible)
                add_d, lic_g, la_g = a1 + a2, l1 + l2, la1 + la2
            net_g = add_d - lost
            new_tot = g_mid + net_g
            lift = net_g / g_mid * 100.0
            fold = (base_lic_dep + lic_g) / base_lic_dep
            results.append((rule, f'{int(pct*100)}%', shift, net_g, new_tot, lift, lic_g, fold, la_g))

    # Assert headline hybrid50 10%-20% benchmarks from Main Text & SI
    h10 = next(x for x in results if x[0] == 'hybrid50' and x[1] == '10%')
    h20 = next(x for x in results if x[0] == 'hybrid50' and x[1] == '20%')
    assert abs(h10[5] - 29.12) < 0.2 and abs(h10[7] - 8.13) < 0.1
    assert abs(h20[5] - 48.16) < 0.2 and abs(h20[7] - 9.05) < 0.1

    with open(os.path.join(out_dir, '04_reallocation_counterfactual.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Rule', 'Shift_Pct', 'Shift_GW', 'Net_Gain_Deaths', 'New_Global_Deaths', 'Lift_Pct',
                    'LIC_Dep_Gain', 'LIC_Fold_Change', 'LowAccess_Dep_Gain'])
        for row in results:
            w.writerow([row[0], row[1], f'{row[2]:.3f}', f'{row[3]:.0f}', f'{row[4]:.0f}',
                        f'{row[5]:.2f}', f'{row[6]:.0f}', f'{row[7]:.2f}', f'{row[8]:.0f}'])

    print(f'[04] Verified: 16 donors ({donor_cap:.2f} GW) | Hybrid50 10-20% lift = +{h10[5]:.1f}% to +{h20[5]:.1f}% | '
          f'LIC deployment fold-change = {h10[7]:.1f}x to {h20[7]:.1f}x')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-data', required=True)
    ap.add_argument('--out-dir', default='outputs')
    args = ap.parse_args()
    run(args.source_data, args.out_dir)
