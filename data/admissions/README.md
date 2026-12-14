# data/admissions

대학·학과별 정시 입시결과(입결)를 학년도별 CSV로 둔다. 파일명: `YYYY_jeongsi.csv` (예: `2026_jeongsi.csv`).

| 컬럼 | 설명 |
|---|---|
| year | 학년도 (예: 2026) |
| univ | 대학명 |
| dept | 모집단위(학과) |
| gun | 군 (가/나/다) |
| track | 계열 (인문/자연/예체능/통합) |
| quota_initial | 최초 모집인원 |
| quota_final | 최종 모집인원 (수시 이월 반영) |
| applicants | 지원자 수 |
| competition | 경쟁률 |
| refill_rank | 충원합격 수 (추가합격 인원) |
| cut_50 | 최종등록자 50% 컷 (백분위 평균 또는 환산점수) |
| cut_70 | 최종등록자 70% 컷 |
| cut_unit | 컷 단위 (percentile_avg / converted_score) |
| source | 출처 (대학 입학처 / 대입정보포털 어디가 등) |

값이 없으면 비워 두고 추정치로 채우지 않는다.
