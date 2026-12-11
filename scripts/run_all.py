#!/usr/bin/env python3
"""Run all five reproduction and verification scripts sequentially."""

import argparse
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description='Reproduce all core results and figures from Source Data.')
    ap.add_argument('--source-data', required=True, help='Path to published Source Data Excel workbook')
    ap.add_argument('--out-dir', default='outputs', help='Output directory for reproduced CSVs and figures')
    args = ap.parse_args()

    sdir = os.path.dirname(os.path.abspath(__file__))
    scripts = [
        '01_supply_and_emissions.py',
        '02_health_equity_and_sensitivity.py',
        '03_valuation_and_manufacturing.py',
        '04_deployment_reallocation_counterfactual.py',
        '05_plot_core_figures.py',
    ]
    for sc in scripts:
        cmd = [sys.executable, os.path.join(sdir, sc), '--source-data', args.source_data, '--out-dir', args.out_dir]
        res = subprocess.run(cmd, check=True)
    print('\nALL 5 REPRODUCTION SCRIPTS PASSED 100%!')


if __name__ == '__main__':
    main()
