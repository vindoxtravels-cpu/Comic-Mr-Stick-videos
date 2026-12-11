#!/bin/bash
cd "$(dirname "$0")"
python3 make_voices_mom.py
echo
echo "Finished. You can close this window."
sleep 3
