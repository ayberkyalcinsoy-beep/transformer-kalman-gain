#!/bin/bash
# Usage: parallel_time.sh <scratch dir>; run from the repo root.
SP="$1"; PY=.venv/Scripts/python; S="$SP/parallel_time.py"; R=.
echo "== 3 GPU trainings at once (2 threads each)"
for i in 1 2 3; do $PY "$S" $R cuda 2 gpu$i & done; wait
echo "== 1 CPU training, 3 threads"
$PY "$S" $R cpu 3 cpu1
echo "== 3 CPU trainings at once (3 threads each)"
for i in 1 2 3; do $PY "$S" $R cpu 3 cpu$i & done; wait
echo "== 2 CPU trainings at once (5 threads each)"
for i in 1 2; do $PY "$S" $R cpu 5 cpu$i & done; wait
echo "== done"
