#!/bin/sh
# U: change the rule file while dockerd keeps running. Run inside nmm-authz-a.
R=/etc/ratchet/rules.json
pid0=$(pidof dockerd)
put() { # rev mode min_bytes  (atomic replace via rename)
  jq --argjson rev $1 --arg mode $2 --argjson min $3 '.revision=$rev | .rules[0].mode=$mode | .rules[0].min_bytes=$min' /spike/rules/rules.json > $R.tmp && mv $R.tmp $R
}
try() { # label run-args...
  l=$1; shift
  s=$(date +%s.%N); m=$(docker run --rm "$@" alpine:3.22 true 2>&1) && r=allowed || r=denied; e=$(date +%s.%N)
  printf '%s\t%s\t%.3fs\t%s\n' "$l" "$r" "$(echo "$e - $s" | bc)" "$(echo "$m" | grep -o '\[R-[^]]*\]' | head -1)"
}
put 1 enforce 0;          try "rev1 enforce, no limit"
put 2 audit 0;            try "rev2 audit, no limit"
put 3 enforce 134217728;  try "rev3 enforce min=128MiB, 64m" --memory 64m; try "rev3 enforce min=128MiB, 256m" --memory 256m
echo '{"revision": 4, "rules": [' > $R.tmp && mv $R.tmp $R
                          try "rev4 invalid JSON, 64m (expect rev3 kept)" --memory 64m
rm -f $R;                 try "rule file deleted, 64m (expect rev3 kept)" --memory 64m
put 5 enforce 0;          try "rev5 enforce, no limit"; try "rev5 enforce, 64m" --memory 64m
pid1=$(pidof dockerd)
echo "dockerd pid before=$pid0 after=$pid1 (same => no restart)"
grep -h 'rules:' /var/log/ratchet/eval.log | tail -6
