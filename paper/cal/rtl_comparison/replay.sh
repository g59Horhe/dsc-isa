#!/usr/bin/env bash
# Usage: bash replay.sh [path-to-local-cv32e40p-git-checkout]
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
cv=$(realpath "${1:-$src/../../../third_party/cv32e40p}")
out=$(mktemp -d "${TMPDIR:-/tmp}/rtl-loop-XXXXXXXX")
echo "Keeping replay logs and CSVs in $out"
cd "$out"
cp "$src"/{probe.cpp,probe.sv,build.sh} .
mkdir CP RI PX FLEX BRV
git -C "$cv" archive b353438ff469c030c89f6804f3b24a2852880e8b rtl bhv | tar -xf - -C CP
git -C "$cv" archive be1fdf506facb6468a41ed325dcbfaa88a4e0c51 rtl | tar -xf - -C RI
fetch_rtl() {
  if [[ -n "${RTL_ARCHIVES:-}" ]]; then
    cp "$RTL_ARCHIVES/$3.tgz" "$3.tgz"
  else
    curl -fsSL "https://codeload.github.com/$1/tar.gz/$2" -o "$3.tgz"
  fi
  python3 - "$3.tgz" "$2" <<'CHECK'
import sys,tarfile
with tarfile.open(sys.argv[1]) as f:
    if f.pax_headers.get('comment') != sys.argv[2]:
        sys.exit('Unexpected source revision in ' + sys.argv[1])
CHECK
    tar -xzf "$3.tgz" --strip-components=1 -C "$3" --wildcards "*/rtl/*" "${@:4}"
}
fetch_rtl x-heep/cv32e40px 1f75b23d2388c861cfc9660aee8a9961ea25134f PX '*/bhv/*'
fetch_rtl pulp-platform/flex-v e9355c2f6ec4c105abdff39489e5d1be93bc4374 FLEX
fetch_rtl BrendanJamesLynskey/BRV32P_RISCV_Core 942cd87f0a89b44a071b648a2fdf1ff2ca69bf5c BRV
verilator --version
for core in CP PX RI FLEX BRV; do
  bash build.sh "$core" "$core" PX >"$core.log" 2>&1 || { tail -30 "$core.log"; exit 1; }
  "./obj_$core/Vprobe" "$core" > "$core.csv"
done
python3 "$src/check.py" "$out"
