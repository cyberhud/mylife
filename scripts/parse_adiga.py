"""대학어디가 수능위주전형 결과 HTML → data/admissions/{YEAR}_jeongsi.csv

입력: scripts/crawl_adiga.sh 가 받은 <RAW_DIR>/{searchSyr}_{unvCd}.html
      searchSyr 페이지에는 '전년도' 결과가 실린다 (searchSyr 2027 → 2026학년도 결과).
실행: python3 scripts/parse_adiga.py <RAW_DIR> <univ_codes.json>
"""
import csv, json, pathlib, re, sys
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/admissions"

COLS = [
    "year", "univ", "campus", "unv_cd", "jeonhyeong", "is_general", "gun", "dept", "track",
    "quota_initial", "quota_carryover", "quota_final", "competition", "applicants_est", "refill_rank",
    "conv_50", "conv_70",
    "kor_50", "math_50", "inq1_50", "inq2_50", "avg_pct_50", "hist_50", "eng_50", "inq_type_50",
    "kor_70", "math_70", "inq1_70", "inq2_70", "avg_pct_70", "hist_70", "eng_70", "inq_type_70",
    "cut_70", "cut_70_basis", "note", "source",
]

SCI = re.compile(r"공학|과학|수학|물리|화학|생명|생물|의예|의학|의과|치의|약학|간호|컴퓨터|소프트웨어|데이터|인공지능|AI|반도체|건축|기계|전기|전자|소재|바이오|보건|식품|환경|통계|에너지|통신|모빌리티|보안|자연|수의|건설|토목|도시공|교통|조경|원예|천문|대기|지구|IT|ICT|나노|산업공|산업시스템|첨단|양자|원자|물리치료|작업치료|임상병리|방사선|치위생|응급구조")
HUM = re.compile(r"인문|어문|문학|언어|국어|영어|사학|역사|철학|경영|경제|행정|정치|사회|미디어|교육학|법|무역|통상|외교|심리|광고|관광|한국학|중국|일본|문헌|아동|가족|소비자|세무|회계|어과|어학|국제|윤리|신학|불교|문화|언론|상경")
ARTS_DEPT = re.compile(r"디자인|미술|체육|음악|패션|의상|도예|섬유|동양화|서양화|한국화|조소|회화|판화|공예|무용|연극|영화|공연|성악|작곡|피아노|관현악|국악|골프|태권도|만화|애니메이션|사진|조형|^영상학과|^예술학과|스포츠(?!경영|산업|과학|의학|레저학과\(인문)|경호|연기|뮤지컬|모델|뷰티|메이크업")
ARTS = re.compile(r"예체능|체능|실기|예능|미술|디자인|음악|체육|무용|연극|영화|공연|성악|작곡|피아노|관현악|국악|회화|조소|공예|스포츠|골프|태권도|뷰티|패션")


def norm_univ(label):
    """'가천대학교[본교]1건' → ('가천대학교', '본교')"""
    m = re.match(r"(.+?)\[(.+?)\]", label)
    return (m.group(1), m.group(2)) if m else (re.sub(r"\d+건$", "", label), "")


def f(v):
    v = v.strip().replace(",", "")
    try:
        return float(v)
    except ValueError:
        return None


def score(v):
    """점수 칸: 0 또는 빈칸은 미공개('-')로 본다 (어디가 화면 표시 규칙과 같음)."""
    x = f(v)
    return "" if x is None or x == 0 else (int(x) if x == int(x) else x)


def count(v):
    x = f(v)
    return "" if x is None else (int(x) if x == int(x) else x)


def inquiry(cells):
    """탐구 6칸(탐구1 사/과/직, 탐구2 사/과/직) → (탐구1, 탐구2, 유형)"""
    vals, kinds = [], ""
    for grp in (cells[0:3], cells[3:6]):
        got = [(k, f(c)) for k, c in zip("사과직", grp) if f(c)]
        if got:
            vals.append(got[0][1]); kinds += got[0][0]
        else:
            vals.append(None)
    norm = lambda x: "" if x is None else (int(x) if x == int(x) else x)
    return norm(vals[0]), norm(vals[1]), kinds


def track(dept, jh, inq):
    if ARTS.search(jh) or re.search(r"예체능|체능", dept) or ARTS_DEPT.search(dept):
        return "예체능"
    if re.search(r"\(자연|자연\)|자연계", dept + jh): return "자연"
    if re.search(r"\(인문|인문\)|인문계|\(상경\)", dept + jh): return "인문"
    name = dept.replace("전공", "")
    s, h = bool(SCI.search(name)), bool(HUM.search(name))
    if s != h: return "자연" if s else "인문"
    if inq in ("과과", "과"): return "자연"
    if inq in ("사사", "사"): return "인문"
    return "통합"


def cut70(k, m, t1, t2):
    if "" in (k, m, t1): return ""
    b = t1 if t2 == "" else t2
    return round((k + m + (t1 + b) / 2) / 3, 2)


def parse_file(path, univ, campus, code):
    syr = int(path.stem.split("_")[0])
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "lxml")
    rows = []
    for t in soup.find_all("table"):
        title_el = t.find_previous(lambda x: x.name in ("h4", "h5", "strong", "p", "span", "div")
                                   and x.get_text(strip=True).startswith("수능") and len(x.get_text(strip=True)) < 80)
        jh = title_el.get_text(strip=True) if title_el else ""
        body = t.find("tbody")
        if not body:
            continue
        general = not re.search(r"고른기회|농어촌|특성화|기초|저소득|차상위|특수교육|기회균형|재직자|북한|탈북|서해|만학도|장애|보훈|지역균형|지역인재|지역기회|군위탁|계약학과|성인학습|평생|특기자|다문화|사회배려|사회통합|배려|자립|소방|국가유공|새터민|선취업|외국인|전문대", jh)
        for tr in body.find_all("tr"):
            td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
            if len(td) < 9:
                continue
            gun_m = re.search(r"\((가|나|다)\)", td[0])
            r = dict.fromkeys(COLS, "")
            r.update(year=syr - 1, univ=univ, campus=campus, unv_cd=code, jeonhyeong=jh,
                     is_general="Y" if general else "N", gun=gun_m.group(1) if gun_m else td[0],
                     dept=td[1], quota_initial=count(td[2]), quota_carryover=count(td[3]),
                     quota_final=count(td[4]), competition=count(td[5]), refill_rank=count(td[6]),
                     conv_50=score(td[7]), conv_70=score(td[8]),
                     source=f"adiga.kr 수능위주전형 결과(searchSyr={syr}, unvCd={code})")
            if isinstance(r["competition"], (int, float)) and isinstance(r["quota_final"], int) \
                    and r["competition"] > 0 and r["quota_final"] > 0:
                r["applicants_est"] = round(r["competition"] * r["quota_final"])
            if len(td) >= 31:
                i1a, i2a, ta = inquiry(td[11:17])
                i1b, i2b, tb = inquiry(td[22:28])
                r.update(kor_50=score(td[9]), math_50=score(td[10]), inq1_50=i1a, inq2_50=i2a,
                         avg_pct_50=score(td[17]), hist_50=score(td[18]), eng_50=score(td[19]), inq_type_50=ta,
                         kor_70=score(td[20]), math_70=score(td[21]), inq1_70=i1b, inq2_70=i2b,
                         avg_pct_70=score(td[28]), hist_70=score(td[29]), eng_70=score(td[30]), inq_type_70=tb)
                r["cut_70"] = cut70(r["kor_70"], r["math_70"], r["inq1_70"], r["inq2_70"])
                if r["cut_70"] != "":
                    r["cut_70_basis"] = "국수탐계산"
                elif r["avg_pct_70"] != "":
                    r["cut_70"], r["cut_70_basis"] = r["avg_pct_70"], "공시평균백분위"
            else:
                r["note"] = " ".join(td[9:]).strip()
            r["track"] = track(r["dept"], jh, r["inq_type_70"] or r["inq_type_50"])
            rows.append(r)
    return rows


def main(raw_dir, codes_json):
    names = json.load(open(codes_json, encoding="utf-8"))
    by_year = {}
    for p in sorted(pathlib.Path(raw_dir).glob("*_*.html")):
        code = p.stem.split("_")[1]
        univ, campus = norm_univ(names.get(code, code))
        for r in parse_file(p, univ, campus, code):
            by_year.setdefault(r["year"], []).append(r)
    for y, rows in sorted(by_year.items()):
        out = OUT / f"{y}_jeongsi.csv"
        with out.open("w", newline="", encoding="utf-8-sig") as fp:
            w = csv.DictWriter(fp, COLS)
            w.writeheader()
            w.writerows(rows)
        g = [r for r in rows if r["is_general"] == "Y"]
        print(f"{out.relative_to(ROOT)}: {len(rows)} rows (일반전형 {len(g)}), "
              f"{len({r['unv_cd'] for r in rows})} campuses, 70%컷 있음 {sum(1 for r in g if r['cut_70'] != '')}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
