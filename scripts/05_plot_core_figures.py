#!/usr/bin/env python3
"""Reproduce publication-grade 400-DPI diagnostic figures (Figure 5 bilateral flows,
Figure 6a valuation stacks, and Supplementary Figure 13d reallocation Pareto) directly
from Source Data."""

import argparse
import os
import numpy as np
import openpyxl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def run(source_data_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(source_data_path, data_only=True, read_only=True)

    # 1. Reproduce Figure 5 (Unified WB FY2026 bilateral flow heatmaps with matched dual colorbars)
    import matplotlib.colors as mcolors
    import matplotlib.patches as mpatches

    groups = ['HIC-OECD', 'HIC-other', 'UMIC', 'LMIC', 'LIC']
    ds25 = list(wb['Data sheet 13'].iter_rows(values_only=True))
    h_mat = next(i for i, r in enumerate(ds25) if r[0] == 'Deployment income group')
    mat = np.zeros((5, 5))
    for r in ds25[h_mat + 1: h_mat + 26]:
        i = groups.index(r[0]); j = groups.index(r[1])
        mat[i, j] = float(r[2])
    row_sums = mat.sum(axis=1)
    col_sums = mat.sum(axis=0)
    col_pct = mat / col_sums[None, :] * 100.0
    row_pct = mat / row_sums[:, None] * 100.0

    cmap_diag = mcolors.LinearSegmentedColormap.from_list('Blues_clean', plt.cm.Blues(np.linspace(0.04, 0.90, 256)))
    cmap_off = mcolors.LinearSegmentedColormap.from_list('YlOrRd_clean', plt.cm.YlOrRd(np.linspace(0.02, 0.85, 256)))
    norm_diag = mcolors.Normalize(vmin=0, vmax=100)
    norm_off = mcolors.Normalize(vmin=0, vmax=50)

    def _tc(rgba):
        return 'white' if (0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]) < 0.52 else '#111111'

    fig = plt.figure(figsize=(11.4, 7.4), dpi=400, facecolor='white')
    for p_idx, (letter, subtitle, P, x0) in enumerate([
        ('a', 'Origin of recipient benefits (columns = 100%)', col_pct, 0.145),
        ('b', 'Destination of deployment benefits (rows = 100%)', row_pct, 0.615),
    ]):
        ax = fig.add_axes([x0, 0.295, 0.30, 0.46])
        for r_i in range(5):
            for c_i in range(5):
                v = P[r_i, c_i]
                col = cmap_diag(norm_diag(v)) if r_i == c_i else cmap_off(norm_off(v))
                ax.add_patch(mpatches.Rectangle((c_i, 4 - r_i), 1, 1, facecolor=col, edgecolor='white', linewidth=1.4))
                txt = '<0.1' if (0 < v < 0.05) else f'{v:.1f}'
                ax.text(c_i + 0.5, 4 - r_i + 0.5, txt, ha='center', va='center', fontsize=12.2, color=_tc(col))
        ax.set_xlim(0, 5); ax.set_ylim(0, 5)
        ax.set_xticks(np.arange(5) + 0.5); ax.set_xticklabels(groups, rotation=90, fontsize=11.8)
        ax.tick_params(axis='x', length=0, pad=6)
        if p_idx == 0:
            ax.set_yticks(np.arange(5) + 0.5); ax.set_yticklabels(groups[::-1], fontsize=11.8)
            ax.tick_params(axis='y', length=0, pad=6)
        else:
            ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        for c_i in range(5):
            ax.text(c_i + 0.5, 5.15, f'{round(col_sums[c_i]):,}', ha='center', va='bottom', rotation=90, fontsize=11.8)
        for r_i in range(5):
            ax.text(5.14, 4 - r_i + 0.5, f'{round(row_sums[r_i]):,}', ha='left', va='center', fontsize=11.8)
        fig.text(x0 - (0.115 if p_idx == 0 else 0.060), 0.915, letter, fontsize=16, fontweight='bold', va='center')
        fig.text(x0 + 0.15, 0.915, subtitle, fontsize=11.2, ha='center', va='center', color='#222222')

    fig.text(0.53, 0.148, 'Recipient income group', ha='center', va='center', fontsize=12.8)
    fig.text(0.015, 0.525, 'Deployment income group', ha='center', va='center', rotation=90, fontsize=12.8)
    cax_d = fig.add_axes([0.22, 0.072, 0.25, 0.024])
    cb_d = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap_diag, norm=norm_diag), cax=cax_d, orientation='horizontal', ticks=[0, 25, 50, 75, 100])
    cb_d.ax.tick_params(labelsize=11); cb_d.set_label('Within group, diagonal (%)', fontsize=11.8, labelpad=4)
    cax_o = fig.add_axes([0.59, 0.072, 0.25, 0.024])
    cb_o = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap_off, norm=norm_off), cax=cax_o, orientation='horizontal', ticks=[0, 10, 20, 30, 40, 50])
    cb_o.ax.tick_params(labelsize=11); cb_o.set_label('Between groups, off-diagonal (%)', fontsize=11.8, labelpad=4)
    fig.savefig(os.path.join(out_dir, 'Figure5_reproduced_400dpi.png'), dpi=400, facecolor='white')
    plt.close(fig)

    # 2. Reproduce Supplementary Figure 13d (Reallocation Pareto) from Data sheet 19
    ds33 = list(wb['Data sheet 19'].iter_rows(values_only=True))
    h_cf = next(i for i, r in enumerate(ds33) if r[0] == 'Reallocation rule')
    cf_by_rule = {}
    for r in ds33[h_cf + 1: h_cf + 13]:
        cf_by_rule.setdefault(r[0], []).append((r[1], float(r[5]), float(r[8])))

    fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=400)
    palette = ['#1B6CA8', '#3B9C9C', '#E07A5F', '#7B4F9D']
    markers = ['o', 's', '^', 'D']
    for (rname, pts), col, mk in zip(cf_by_rule.items(), palette, markers):
        xs = [p[2] for p in pts]; ys = [p[1] for p in pts]
        ax.plot(xs, ys, '-'+mk, color=col, lw=2.0, ms=6.5, label=rname)
        for lbl, y, x in pts:
            ax.annotate(lbl, (x, y), textcoords='offset points', xytext=(4, 4), fontsize=7.5, color=col)
    ax.set_xlabel('FY2026 LIC deployment-attributed deaths (fold-change vs baseline)', fontsize=9)
    ax.set_ylabel('Global avoided mortality lift (%)', fontsize=9)
    ax.set_title('Fixed-capacity (102.13 GW) deployment reallocation counterfactual', loc='left', fontsize=9.5, fontweight='bold')
    ax.legend(frameon=False, fontsize=7.5, loc='upper right')
    for sp in ['top', 'right']:
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, 'FigureS13d_reallocation_400dpi.png'), dpi=400, facecolor='white')
    plt.close(fig)

    print('[05] Reproduced Figure5_reproduced_400dpi.png and FigureS13d_reallocation_400dpi.png!')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-data', required=True)
    ap.add_argument('--out-dir', default='outputs')
    args = ap.parse_args()
    run(args.source_data, args.out_dir)
