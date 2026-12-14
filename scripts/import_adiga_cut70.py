"""data/raw/wbhongb01/raw{YEAR}/*.txt → data/admissions/{YEAR}_jeongsi.csv

원자료: github.com/wbhongb01/mock-exam-admission (commit 34c389e)
        — 대학어디가(adiga.kr) '수능위주전형 결과' 공시를 옮겨 적은 텍스트.
원자료 한 줄 형식:
  2026: 군|모집단위|국|수|탐1|탐2|영어등급|평균백분위(대학 공시)|탐구유형
  2025: 군|모집단위|국|수|탐1|탐2|영어등급|(의미 미확인 값)  ← 8번째 열은 쓰지 않음
값은 정시 일반전형 최종등록자 70% 위치 학생 한 명의 과목별 백분위.
실행: python3 scripts/import_adiga_cut70.py
"""
import csv, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/wbhongb01"
OUT = ROOT / "data/admissions"
SOURCE = "adiga.kr 공시(경유: github.com/wbhongb01/mock-exam-admission@34c389e)"
UNIV_NAME = {"한국외대글로벌": "한국외대(글로벌)"}

COLS = ["year", "univ", "dept", "gun", "track", "quota_initial", "quota_final",
        "applicants", "competition", "refill_rank", "cut_50", "cut_70", "cut_unit",
        "kor_70", "math_70", "inq1_70", "inq2_70", "eng_70", "inq_type_70",
        "avg_pct_published", "source"]

SCI = re.compile(r"공학|과학|수학|물리|화학|생명|생물|의예|의학|의과|치의|약학|간호|컴퓨터|소프트웨어|데이터|인공지능|AI|반도체|건축|기계|전기|전자|소재|바이오|보건|식품|환경|통계|에너지|통신|모빌리티|보안|자연|수의|건설|토목|도시공|교통|조경|원예|천문|대기|지구|IT|ICT|나노|산업공|산업시스템|첨단|양자|원자")
HUM = re.compile(r"인문|어문|문학|언어|국어|영어|사학|역사|철학|경영|경제|행정|정치|사회|미디어|교육학|법|무역|통상|외교|심리|광고|관광|한국학|중국|일본|문헌|아동|가족|소비자|세무|회계|어과|어학|국제|윤리|신학|불교|문화|언론|상경")


def track(dept, inq):
    if re.search(r"\(자연|자연\)", dept): return "자연"
    if re.search(r"\(인문|인문\)|\(상경\)", dept): return "인문"
    name = dept.replace("전공", "")
    s, h = bool(SCI.search(name)), bool(HUM.search(name))
    if s != h: return "자연" if s else "인문"
    if inq in ("과과", "과"): return "자연"
    if inq in ("사사", "사"): return "인문"
    return "통합"


def num(v):
    v = v.strip()
    return "" if v in ("", "-") else v


def cut70(k, m, t1, t2):
    try:
        k, m, a = float(k), float(m), float(t1)
    except ValueError:
        return ""
    b = a if t2 in ("", "-") else float(t2)
    return f"{(k + m + (a + b) / 2) / 3:.2f}"


for d in sorted(RAW.glob("raw*")):
    year = d.name[3:]
    rows = []
    for f in sorted(d.glob("*.txt")):
        univ = UNIV_NAME.get(f.stem, f.stem)
        seen = set()
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split("|")
            gun, dept, k, m, t1, t2, eng = (x.strip() for x in p[:7])
            if dept in seen:  # 같은 모집단위 중복 시 첫 값(원자료 주석 기준 일반전형)만
                continue
            seen.add(dept)
            inq = p[8].strip() if len(p) >= 9 else ""
            pub = num(p[7]) if year != "2025" and len(p) >= 8 else ""
            rows.append({
                "year": year, "univ": univ, "dept": dept, "gun": gun,
                "track": track(dept, inq),
                "cut_70": cut70(k, m, t1, t2), "cut_unit": "percentile_avg",
                "kor_70": num(k), "math_70": num(m), "inq1_70": num(t1),
                "inq2_70": num(t2), "eng_70": num(eng), "inq_type_70": inq,
                "avg_pct_published": pub, "source": SOURCE,
            })
    out = OUT / f"{year}_jeongsi.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(out.relative_to(ROOT), len(rows), "rows,", len({r['univ'] for r in rows}), "univs")
