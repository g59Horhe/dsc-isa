#!/usr/bin/env bash
# Verify a saved snapshot without rebuilding RTL or overwriting any files.
set -euo pipefail
cd "$(dirname "$0")"
sha256sum --quiet -c SHA256SUMS
gzip -t formal/evidence/*.vcd.gz
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -r exp formal rtl_comparison "$tmp/"
mkdir "$tmp/gen"
python3 -B "$tmp/exp/mktable.py"
python3 -B "$tmp/formal/mkformal.py"
python3 -B "$tmp/rtl_comparison/mkcomparison.py"
for t in "$tmp"/gen/*.tex; do cmp "$t" "gen/${t##*/}"; done
echo "Saved data and tables verified. Run exp/audit.py with the simulator for the binary and fetch audit."
