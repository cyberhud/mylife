"""성적 → 군별 후보 학과 + 2027 펑크/폭발 신호 (CLAUDE.md §4·§5 보조)

사용: python3 scripts/candidates.py --kor 69 --math 81 --inq1 71 --inq2 98 --eng 2 \
        --track 인문 [--data data/admissions] [--lo -5 --hi 6] [--univ 숭실대학교,...] > out.tsv
비교 지표: 국·수·탐(2과목 평균, 탐구 1과목 반영 학과는 좋은 1과목) 백분위 평균.
대학별 실제 환산식(반영비율·변표·영어)은 반영하지 않은 1차 선별용 값이다.
"""
import argparse, csv, pathlib, re

ap = argparse.ArgumentParser()
for k in ("kor", "math", "inq1", "inq2"): ap.add_argument(f"--{k}", type=float, required=True)
ap.add_argument("--eng", type=int, required=True)
ap.add_argument("--track", default="인문")
ap.add_argument("--data", default="data/admissions")
ap.add_argument("--lo", type=float, default=-5); ap.add_argument("--hi", type=float, default=6)
ap.add_argument("--univ", default="")
a = ap.parse_args()

def load(y):
    p = pathlib.Path(a.data) / f"{y}_jeongsi.csv"
    if not p.exists(): return {}
    out = {}
    for x in csv.DictReader(open(p, encoding="utf-8-sig")):
        if x["is_general"] != "Y": continue
        out.setdefault((x["unv_cd"], x["gun"], x["dept"]), x)
    return out

fl = lambda v: float(v) if v not in ("", None) else None
Y = {y: load(y) for y in range(2022, 2027)}

# 대학 전체 변화(공시 기준·수능 난이도 변화)를 빼고 학과 고유 변화만 보기 위한 대학별 중앙값
import statistics
_univ_dp = {}
for k, x in Y[2026].items():
    p = Y[2025].get(k)
    if p and p.get("avg_pct_70") and x.get("avg_pct_70"):
        _univ_dp.setdefault(k[0], []).append(float(x["avg_pct_70"]) - float(p["avg_pct_70"]))
UNIV_MED = {u: statistics.median(v) for u, v in _univ_dp.items() if len(v) >= 5}
want = set(filter(None, a.univ.split(",")))
tracks = {a.track, "통합"}
cols = ["gun", "univ", "campus", "dept", "track", "my_avg", "cut70_2026", "diff", "zone", "inq_one",
        "eng70", "quota", "competition", "refill", "refill_ratio", "avgpct70_2025", "avgpct70_2026",
        "delta_pct", "delta_pct_rel_univ", "conv70_2025", "conv70_2026", "delta_conv_pct", "cut_hist_2022_2026", "signal_2027"]
print("\t".join(cols))
for k, x in Y[2026].items():
    if x["track"] not in tracks or not x["cut_70"]: continue
    if want and x["univ"] not in want: continue
    one = x["inq2_70"] == "" and x["inq1_70"] != ""
    me = (a.kor + a.math + (max(a.inq1, a.inq2) if one else (a.inq1 + a.inq2) / 2)) / 3
    d = me - float(x["cut_70"])
    if not (a.lo <= d <= a.hi): continue
    zone = "안정" if d >= 3 else "적정" if d >= 0 else "소신" if d >= -2.5 else "상향"
    p25 = Y[2025].get(k, {})
    a25, a26 = fl(p25.get("avg_pct_70")), fl(x["avg_pct_70"])
    c25, c26 = fl(p25.get("conv_70")), fl(x["conv_70"])
    dp = round(a26 - a25, 1) if a25 and a26 else ""
    dc = round((c26 - c25) / c25 * 100, 2) if c25 and c26 else ""
    rel = round(dp - UNIV_MED[k[0]], 1) if dp != "" and k[0] in UNIV_MED else ""
    q, comp, ref = fl(x["quota_final"]), fl(x["competition"]), fl(x["refill_rank"])
    rr = round(ref / q * 100) if q and ref is not None else ""
    hist = "/".join(str(Y[y].get(k, {}).get("avg_pct_70") or "-") for y in range(2022, 2027))
    sig = []
    if rel != "" and rel >= 3: sig.append("2026급등(대학평균대비)→2027펑크기회")
    if rel != "" and rel <= -3: sig.append("2026급락(대학평균대비)→2027폭발주의")
    if comp is not None and 0 < comp < 3: sig.append("저경쟁(<3)")
    if rr != "" and rr >= 200: sig.append("충원200%+")
    if q is not None and q <= 5: sig.append("소수모집")
    print("\t".join(str(v) for v in [x["gun"], x["univ"], x["campus"], x["dept"], x["track"], round(me, 1),
          x["cut_70"], round(d, 1), zone, "Y" if one else "", x["eng_70"], x["quota_final"], x["competition"],
          x["refill_rank"], rr, a25 or "", a26 or "", dp, rel, c25 or "", c26 or "", dc, hist, ";".join(sig)]))
