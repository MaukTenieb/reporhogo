#!/usr/bin/env bash
# ask.sh "do one sentence" : sends orders to BrowRhogo on GitHub, waits, prints the result.
# Several orders: one per argument. Needs gh, signed in to an account that may run the workflow. Orders and results are public.
set -euo pipefail
REPO=${BROW_REPO:-MaukTenieb/reporhogo}
[ $# -gt 0 ] || { sed -n 2,3p "$0"; exit 2; }
if [ "$1" = --lessons ]; then
  # What the earlier runs learned: the whole page, or the part on one site.
  L=$(curl -fsSL "https://raw.githubusercontent.com/$REPO/brow/LESSONS.md")
  [ -n "${2:-}" ] && awk -v s="$2" '/^##+ /{on=(/^### / && index($0,s)>0)} on' <<< "$L" || echo "$L"
  exit
fi
TAG=a$(date +%s)$RANDOM
printf '%s\n' "$@" > "/tmp/$TAG.txt"
jq -n --arg t "$TAG" --rawfile o "/tmp/$TAG.txt" '{ref:"main",inputs:{tag:$t,orders:$o}}' | gh api -X POST "repos/$REPO/actions/workflows/browrhogo.yml/dispatches" --input -
for _ in $(seq 1 450); do
  sleep 4
  D=$(gh api "repos/$REPO/contents/runs?ref=brow" -q '.[].name' 2>/dev/null | grep -- "-$TAG\$" || true)
  [ -n "$D" ] && break
done
[ -n "${D:-}" ] || { echo "Zero result after thirty minutes: https://github.com/$REPO/actions"; exit 1; }
OUT=${BROW_OUT:-/tmp/browrhogo-$TAG}
git clone -q --depth 1 -b brow "https://github.com/$REPO.git" "$OUT"
echo "FILES $OUT/runs/$D"
cat "$OUT/runs/$D/results.md"
