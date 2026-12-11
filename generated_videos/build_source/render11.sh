#!/bin/bash
cd "$(dirname "$0")"
for k in goragunte majestic kia mangalore; do
  if python3 build11.py $k > "../../_work/log_ticket_$k.txt" 2>&1; then
    f=$(python3 -c "import videos11;print(videos11.V['$k']['out'])")
    mv "../$f.part.mp4" "../$f" && echo "OK $f" >> ../../_work/render11_status.txt
  else
    echo "FAIL $k" >> ../../_work/render11_status.txt
  fi
done
echo ALLDONE >> ../../_work/render11_status.txt
