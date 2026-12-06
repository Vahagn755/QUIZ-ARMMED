#!/usr/bin/env bash
# Օգտագործում. tools/release.sh 40   (app_v40.html-ը պետք է արդեն գոյություն ունենա)
# 1) թարմացնում է latest.json և index.html-ի FALLBACK-ը, 2) նախորդ տարբերակը դարձնում է փոքր ուղղորդող ֆայլ (հին հղումները չեն կոտրվում),
# 3) աշխատեցնում է smoke թեստը՝ սխալի դեպքում կանգ է առնում։
set -euo pipefail
cd "$(dirname "$0")/.."
N="$1"; NEW="app_v${N}.html"
[ -f "$NEW" ] || { echo "$NEW չկա"; exit 1; }
# պաշտպանություն. նոր ֆայլը չպետք է լինի ուղղորդող (stub) կամ փոքր
[ "$(wc -c < "$NEW")" -gt 100000 ] || { echo "ՍԽԱԼ. $NEW-ը չափազանց փոքր է (ուղղորդող՞ է). թողարկումը կանգնեցվեց"; exit 1; }
grep -q "location.replace" "$NEW" && { echo "ՍԽԱԼ. $NEW-ը ուղղորդող է"; exit 1; }
OLD=$(python3 -c 'import json;print(json.load(open("latest.json"))["file"])')
echo "{\"file\":\"$NEW\"}" > latest.json
sed -i "s/var FALLBACK = \"[^\"]*\"/var FALLBACK = \"$NEW\"/" index.html
if [ "$OLD" != "$NEW" ] && [ -f "$OLD" ]; then
cat > "$OLD" <<'STUB'
<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MedQuiz Armenia</title>
<style>html,body{margin:0;height:100%;background:#0d0f16}</style>
<script>location.replace("index.html" + location.search + location.hash);</script></head><body></body></html>
STUB
fi
python3 tests/smoke.py
echo "Պատրաստ է. git add -A && git commit && git push"
