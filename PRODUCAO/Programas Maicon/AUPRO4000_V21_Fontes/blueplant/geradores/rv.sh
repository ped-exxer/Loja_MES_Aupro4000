for t in "$@"; do python -I mcpc.py 47124 runtime_get_value "{\"name\":\"$t\"}" | tr -d '\n ' | head -c 300; echo; done
