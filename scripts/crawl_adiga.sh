#!/bin/bash
# 대학어디가(adiga.kr) 대학별 「수능위주전형 결과」를 받아 RAW_DIR에 저장한다.
# 사용: scripts/crawl_adiga.sh <RAW_DIR> <univ_codes.json> [searchSyr ...]
#   searchSyr N 페이지 = (N-1)학년도 결과. 기본 2023~2027 → 2022~2026학년도.
#   univ_codes.json: {"0000149": "연세대학교[본교]", ...} — data/admissions/univ_codes.json
# 요청 간격 1.5초, 이미 받은 파일은 건너뛴다(이어받기). 네트워크에서 www.adiga.kr 허용 필요.
set -u
RAW=$1; CODES=$2; shift 2
YEARS=${*:-"2027 2026 2025 2024 2023"}
mkdir -p "$RAW"; CK=$(mktemp)
codes=$(python3 -c "import json,sys;print(' '.join(json.load(open(sys.argv[1]))))" "$CODES")
for syr in $YEARS; do
  for c in $codes; do
    f="$RAW/${syr}_${c}.html"
    [ -s "$f" ] && grep -q '입시결과\|미제출\|tblBase' "$f" && continue
    for try in 1 2 3; do
      code=$(curl -s -m 60 -b "$CK" -c "$CK" -o "$f" -w "%{http_code}" -X POST \
        https://www.adiga.kr/uct/acd/ade/criteriaAndResultItemNewAjax.do \
        --data "searchSyr=$syr&unvCd=$c&tsrdCmphSlcnArtclUpCd=40&compUnvCd=")
      [ "$code" = "200" ] && break
      echo "retry $syr $c http=$code" >&2; sleep $((try*5))
    done
    sleep 1.5
  done
  echo "done searchSyr=$syr"
done
