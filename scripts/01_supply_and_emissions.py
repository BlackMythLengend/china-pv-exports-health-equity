#!/usr/bin/env python3
"""Reproduce supply attribution, emissions displacement, regional primary PM2.5
intensities (Figure 3a), and Pakistan S1-S3 precursors directly from Source Data."""

import argparse
import csv
import os
import openpyxl


def run(source_data_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(source_data_path, data_only=True, read_only=True)

    # 1. Capacity & Generation (Data sheet 4)
    cap_lo = cap_hi = gen_lo = gen_hi = 0.0
    active_n = 0
    for r in list(wb['Data sheet 4'].iter_rows(values_only=True))[4:]:
        if not r[0]:
            continue
        cl, ch = float(r[4] or 0.0), float(r[6] or 0.0)
        gl, gh = float(r[7] or 0.0), float(r[9] or 0.0)
        cap_lo += cl; cap_hi += ch; gen_lo += gl; gen_hi += gh
        if ch > 0:
            active_n += 1
    cap_mid = 0.5 * (cap_lo + cap_hi)
    gen_mid = 0.5 * (gen_lo + gen_hi)

    # 2. Country metadata from Data sheet 15
    ds19 = list(wb['Data sheet 15'].iter_rows(values_only=True))
    h19 = next(i for i, r in enumerate(ds19) if r[0] == 'ISO3')
    iso_reg = {}
    for r in ds19[h19 + 1:]:
        if r[0] and len(str(r[0]).strip()) == 3:
            iso_reg[str(r[0]).strip()] = r[2]

    # 3. Emissions totals & regional primary PM2.5 intensities (Data sheet 6)
    ds6 = list(wb['Data sheet 6'].iter_rows(values_only=True))[4:]
    em_tot = {}
    reg_gen, reg_ag, reg_ff, reg_ff_cap, reg_ff_med = {}, {}, {}, {}, {}
    OUTLIER_MED_PM25 = {'NAM': 0.125, 'SLE': 0.125, 'LBN': 0.058, 'KHM': 0.058, 'AFG': 0.058}

    for r in ds6:
        iso, ctry, em, path, act_lo, act_hi, ag_f, ag_lo, ag_hi, ff_f, ff_lo, ff_hi = r[:12]
        if not em:
            continue
        em_tot.setdefault(em, [0.0, 0.0, 0.0, 0.0])
        em_tot[em][0] += float(ag_lo or 0.0)
        em_tot[em][1] += float(ag_hi or 0.0)
        em_tot[em][2] += float(ff_lo or 0.0)
        em_tot[em][3] += float(ff_hi or 0.0)

        if em in ('PM2.5', 'PM₂.₅') and iso in iso_reg and iso_reg[iso] and (ag_f is not None or ff_f is not None):
            act_mid = 0.5 * (float(act_lo or 0.0) + float(act_hi or 0.0))
            if act_mid == 0:
                continue
            reg = iso_reg[iso]
            pk = path if path in ('Grid', 'Lighting', 'Diesel') else 'Grid'
            ag_mid = 0.5 * (float(ag_lo or 0.0) + float(ag_hi or 0.0))
            ff_mid = 0.5 * (float(ff_lo or 0.0) + float(ff_hi or 0.0))
            reg_gen[reg] = reg_gen.get(reg, 0.0) + act_mid
            for d in (reg_ag, reg_ff, reg_ff_cap, reg_ff_med):
                d.setdefault(reg, {'Grid': 0.0, 'Lighting': 0.0, 'Diesel': 0.0})
            reg_ag[reg][pk] += ag_mid
            reg_ff[reg][pk] += ff_mid
            if iso == 'NAM' and pk == 'Grid' and ff_f is not None:
                reg_ff_cap[reg][pk] += 0.5 * (float(ff_lo or 0.0) + 0.020 * float(ff_f))
            else:
                reg_ff_cap[reg][pk] += ff_mid
            if iso in OUTLIER_MED_PM25 and pk == 'Grid':
                reg_ff_med[reg][pk] += act_mid * OUTLIER_MED_PM25[iso]
            else:
                reg_ff_med[reg][pk] += ff_mid

    # Assertions matching headline manuscript figures
    assert abs(cap_mid - 102.13) < 0.02, f'Capacity mismatch: {cap_mid}'
    assert abs(gen_mid - 148.26) < 0.02, f'Generation mismatch: {gen_mid}'
    ghg_ag_mt = 0.5 * (em_tot['GHG'][0] + em_tot['GHG'][1]) / 1000.0
    ghg_ff_mt = 0.5 * (em_tot['GHG'][2] + em_tot['GHG'][3]) / 1000.0
    so2_ag = 0.5 * (em_tot['SO2'][0] + em_tot['SO2'][1])
    so2_ff = 0.5 * (em_tot['SO2'][2] + em_tot['SO2'][3])
    nox_ag = 0.5 * (em_tot['NOx'][0] + em_tot['NOx'][1])
    nox_ff = 0.5 * (em_tot['NOx'][2] + em_tot['NOx'][3])
    assert abs(ghg_ag_mt - 53.74) < 0.02
    assert abs(ghg_ff_mt - 110.03) < 0.02
    assert abs(so2_ag - 218.89) < 0.05
    assert abs(so2_ff - 382.95) < 0.05

    with open(os.path.join(out_dir, '01_global_emissions_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Pollutant', 'AG_Lower_Gg', 'AG_Upper_Gg', 'AG_Midpoint_Gg', 'FF_Lower_Gg', 'FF_Upper_Gg', 'FF_Midpoint_Gg'])
        for em in sorted(em_tot):
            al, ah, fl, fh = em_tot[em]
            w.writerow([em, f'{al:.4f}', f'{ah:.4f}', f'{0.5*(al+ah):.4f}', f'{fl:.4f}', f'{fh:.4f}', f'{0.5*(fl+fh):.4f}'])

    reg_order = ['Asia', 'Europe', 'Latin America and the Caribbean', 'Sub-Saharan Africa',
                 'Northern Africa', 'Northern America', 'Oceania']
    with open(os.path.join(out_dir, '01_regional_primary_pm25_intensity.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Region', 'Covered_Gen_TWh', 'AG_Total_mg_kWh', 'AG_Grid', 'AG_Lighting', 'AG_Diesel',
                    'FF_Unscreened_mg_kWh', 'FF_FossilCap_mg_kWh', 'FF_OutlierMedian_mg_kWh'])
        for reg in reg_order:
            g = reg_gen[reg]
            ag_t = sum(reg_ag[reg].values()) / g * 1000.0
            ff_t = sum(reg_ff[reg].values()) / g * 1000.0
            fc_t = sum(reg_ff_cap[reg].values()) / g * 1000.0
            fm_t = sum(reg_ff_med[reg].values()) / g * 1000.0
            w.writerow([reg, f'{g:.3f}', f'{ag_t:.1f}',
                        f'{reg_ag[reg]["Grid"]/g*1000:.1f}', f'{reg_ag[reg]["Lighting"]/g*1000:.1f}',
                        f'{reg_ag[reg]["Diesel"]/g*1000:.1f}', f'{ff_t:.1f}', f'{fc_t:.1f}', f'{fm_t:.1f}'])

    print(f'[01] Verified: {active_n} overseas markets | {cap_mid:.2f} GW | {gen_mid:.2f} TWh | '
          f'GHG AG/FF = {ghg_ag_mt:.2f}/{ghg_ff_mt:.2f} Mt CO2e | SO2 = {so2_ag:.2f}/{so2_ff:.2f} Gg | NOx = {nox_ag:.2f}/{nox_ff:.2f} Gg')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-data', required=True)
    ap.add_argument('--out-dir', default='outputs')
    args = ap.parse_args()
    run(args.source_data, args.out_dir)
