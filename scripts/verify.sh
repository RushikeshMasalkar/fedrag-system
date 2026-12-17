#!/bin/bash
# Exercise persistent stages in an isolated synthetic workspace.
set -eu
mkdir -p results
dir=$(mktemp -d results/verify-XXXXXXXX)
for action in prepare build query train evaluate; do
    bash run run --no-sync python -m fedrag "$action" --set "{\"root\":\"$dir\",\"algorithm\":\"fedprox\"}"
done
