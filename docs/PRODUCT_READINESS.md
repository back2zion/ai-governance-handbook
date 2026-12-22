# 제품화 준비 점검 — latex-book (AI Governance Handbook + aigov)

## 판정: 판매 불가

판매 단위를 둘로 나눠 본다.

| 판매 단위 | 판정 | 막힌 이유 |
|---|---|---|
| **책** (manuscript/, LaTeX) | 판매 불가 | ① 작업 트리에 커밋 안 한 대규모 원고 변경(약 7,100줄 삭제, 3장·references.bib 삭제)이 있는데 `main.tex` 는 여전히 3장과 `references.bib` 를 불러옴 → 지금 상태로는 빌드가 깨질 가능성이 큼(빌드는 금지라 미확인) ② 라이선스 충돌: 저장소 LICENSE 는 Apache-2.0 인데 책 판권면은 "All rights reserved" ③ 출판 형태(자가 출판/출판사 계약, ISBN, 가격) 미정 ④ 원고 폴더에 일회성 보조 스크립트 20여 개·빌드 산출물(.aux/.blg)이 섞여 있음 |
| **aigov 파이썬 패키지** (core/ + aigov/) | 판매 불가 | ① 이번에 처음 단위 테스트 20개를 만들었지만 실제 의존성 버전(pandas<3)으로는 안 돌려 봄(빌린 환경은 pandas 3.1.1) ② 의존성 라이선스: 노트북이 BSL(사용 제한) 패키지 `sdv`(ch15·ch12b), `alibi`/`alibi-detect`(설치 줄)를 씀 ③ 기능 범위가 작음(공정성 지표 3개·PSI·체크리스트 13개) — 오픈소스 Fairlearn/Evidently 대비 판매 가치 미확인 ④ 화면 없음(CLI·노트북만), PyPI 배포 안 됨 ⑤ 선언된 의존성(mlflow·shap·evidently·fairlearn 등)을 core 코드는 쓰지 않음 — 설치가 불필요하게 무거움 |

현실적인 판매 형태: **책이 본체, aigov 는 책의 실습 부록(오픈소스)**. 따로 팔 패키지로 보기에는 기능이 얇다.

---

## 2026-12-23 점검

### 1. 저장소 상태
- 브랜치 `main`, 원격 `origin`(GitHub `back2zion/ai-governance-handbook`), 점검 시작 때 원격과 앞 0·뒤 0.
- 커밋 안 한 기존 변경(건드리지 않음): 수정 12(Makefile, `manuscript/main.tex`, 장 `.tex` 10개), 삭제 2(`manuscript/chapters/03_ethics_operationalization.tex`, `manuscript/references.bib`), 새 파일 3(`notebooks/*.json` — 실험·모델 카드·승인 보고서 예시 결과물).
- 추적 중 비밀처럼 보이는 파일: 없음(`.env`·key·token 이름 파일 없음, 키 패턴 검색 결과 없음).

### 2. 무엇이고 누가 쓰나
- 책: 한국 AI 기본법·EU AI Act·NIST AI RMF 조항을 코드로 옮겨 보여 주는 AI 거버넌스 실무서. 독자는 기업 AI 거버넌스 담당자·ML 엔지니어·감사 담당.
- aigov: 책의 실습 도구. `check`(공정성: DP Ratio·EO Diff·Disparate Impact), `drift`(PSI), `audit`(13개 체크리스트 점수·위험 등급). 노트북 20개, 일부러 편향·드리프트를 넣은 예제 CSV 3개.

### 3. 실행 방법·테스트 현황
- 실행(uv 기준, 오늘 README 반영):
  ```bash
  uv sync
  uv run python -m aigov check --data data/biased_hiring.csv
  uv run python -m aigov drift --data data/drifted_credit.csv --split-column split
  uv run python -m aigov audit --checklist checklist.json --output audit.json
  uv run --extra dev pytest -q tests
  ```
- `uv lock` 성공(275개 패키지 해석, `uv.lock` 커밋). `uv sync` 는 하지 않음(설치 금지).
- 테스트: 오늘 전엔 0개 → `tests/` 20개 작성, **빌린 가상환경**(`~/projects/enterprise-ai/education/child-edu/nl2sql-kit/.venv/bin/python`, pandas 3.1.1·numpy 2.4.6·pytest 9.2.0)으로 `tests/` 만 실행: **20 passed**.
- CLI 수동 확인(같은 환경): `check` 예제 → DP Ratio 0.475·HIGH(README 와 일치), `drift --data ... --split-column split` → 3개 열 모두 드리프트, 없는 열 → 한 줄 오류·종료 코드 2.
- 돌리지 않은 것: LaTeX 빌드(금지), 노트북 실행, Docker 빌드, CI.
- CI(`.github/workflows/`): 노트북 JSON 유효성·인라인 파이썬 감사·SBOM 갱신. **`tests/` 를 돌리는 단계는 아직 없음.**

### 4. 라이선스·의존 모델·유료 키
- 저장소: Apache-2.0(LICENSE 있음). 책 판권면(`manuscript/main.tex`)은 "All rights reserved" → 충돌, 사람이 정할 것.
- 파이썬 의존성: fairlearn(MIT)·shap(MIT)·mlflow(Apache)·diffprivlib(MIT)·evidently(Apache)·scikit-learn(BSD)·pandas/numpy/scipy(BSD)·matplotlib(PSF 계열)·torch(BSD)·flwr(Apache)·opacus(Apache)·captum(BSD)·dvc(Apache) — 상용 문제 없음.
- **사용 제한 라이선스**: `sdv`(Business Source License 1.1, requirements.txt·`[all]` extra, ch15 노트북 `CTGANSynthesizer`), `alibi`·`alibi-detect`(BSL 1.1, ch12b 노트북 설치 줄). aigov 코어는 둘 다 쓰지 않음. 대안: 합성 데이터는 직접 구현(가우시안 코퓰라는 scipy 로 가능) 또는 `synthcity`(Apache-2.0) 후보, 드리프트·설명은 이미 있는 evidently·shap. 노트북은 책 본문과 묶여 있어 오늘 바꾸지 않음.
- 모델 가중치·유료 API 키: 없음. 동작에 키가 필요 없음.

### 5. 백엔드·데이터 점검
| 항목 | 상태 | 근거 |
|---|---|---|
| CSV 적재 오류(없음·빈 파일·파싱 실패·인코딩) | 고침 | `aigov/__main__.py::_read_csv` — 종전엔 FileNotFound 외엔 스택트레이스 |
| 필수 열 검증(민감 속성·정답·예측) | 고침 | `cmd_check` — 종전엔 민감 속성 열이 없으면 ValueError 스택트레이스 |
| 레이블 형식(0/1) 검증 | 고침 | `core/fairness.py::FairnessAuditor._as_binary` — 종전엔 "yes/no" 문자열이 그대로 계산되다 터짐 |
| 행 수 불일치 | 고침 | `FairnessAuditor.audit` — 종전엔 IndexError |
| 민감 속성 결측 행 | 고침 | 종전엔 NaN 행이 집단에서 조용히 빠져 지표 왜곡 → 이제 개수와 함께 오류 |
| PSI 결측 처리 | 고침(결함) | `core/drift.py::_check_feature` — 비율 분모에 NaN 이 포함돼 같은 분포에 결측 100행만 섞어도 PSI 0.347(드리프트 오탐) → 결측 뺀 개수로 정규화 |
| 비교할 열이 없음 / 숫자 아닌 열 | 고침 | `DriftDetector.detect` — 종전엔 빈 결과로 "드리프트 없음" 통과, 또는 TypeError |
| 체크리스트 JSON 검증 | 고침 | `core/audit.py::_validate_manual_checks` — 종전엔 오타 키가 점수 분모를 늘리고, 문자열 값은 TypeError, 깨진 JSON 은 스택트레이스 |
| 종료 코드 규약 | 고침 | 0 충족·1 위험·2 입력 오류(종전엔 입력 오류와 위험이 모두 1) |
| 출력 파일 쓰기 실패(권한·폴더 없음) | 미확인 | `--output` 경로 오류는 아직 스택트레이스 |
| 단일 클래스·한 집단만 있는 데이터 | 확인함 | `_compute_metrics` 가 집단 1개면 1.0/0.0 반환(위험 LOW) — 거짓 통과 가능성, 경고 문구 필요(미해결) |
| DB·마이그레이션·트랜잭션·동시성 | 해당 없음 | 저장소에 DB 없음(파일 입출력만) |
| 로그에 민감정보 | 확인함 | 출력은 집단별 비율·지표뿐, 행 단위 데이터 출력 없음 |
| 감사 기록 무결성 | 결함(미해결) | `AuditRecord` JSON 에 서명·해시 체인 없음, `audit_id` 는 이름+시각 해시 12자리 — "감사 증적"으로 팔려면 부족 |

### 6. 제품화까지 모자란 것(우선순위)
1. 책 원고의 커밋 안 한 대규모 삭제를 작성자가 정리(의도한 축약인지 확인) 후 빌드 확인.
2. 라이선스 정리: 코드 Apache-2.0 / 원고 별도 라이선스로 나누기(예: `LICENSE` 는 코드만, 원고는 판권 표기).
3. CI 에 `pytest tests` 단계 추가, pandas<3 실제 환경에서 테스트 재확인.
4. 노트북의 BSL 의존성(sdv·alibi) 대체.
5. 의존성 정리: core 가 쓰는 것은 pandas·numpy 뿐 — 나머지는 `[notebooks]` extra 로 옮겨 설치를 가볍게.
6. Dockerfile 주석("torch 제외")과 달리 requirements.txt 에 torch 포함, jupyter 는 빠져 있어 `CMD jupyter` 가 실패할 수 있음(미확인).
7. 원고 폴더의 일회성 스크립트·빌드 산출물 정리(`.gitignore`).
8. 감사 기록 서명·출력 경로 오류 처리·단일 집단 경고.

### 7. 오늘 한 개발
- 커밋 `8c33ed6` — aigov 입력 검증·오류 처리와 첫 단위 테스트 20개(위 표의 "고침" 항목), `drift --data --split-column` 추가, README CLI 예시(존재하지 않던 `--model`/`--report` 옵션) 수정·uv 실행법, `uv.lock` 생성.
- 테스트: 먼저 실패 확인(14 failed/6 passed) → 고친 뒤 `tests/` 20 passed(빌린 가상환경).

### 공통 요소
- uv 통일(pyproject + uv.lock)·"빌린 가상환경으로 테스트" 방식은 다른 파이썬 프로젝트와 같음.
- 공정성·드리프트·감사 체크리스트(`core/`)는 다른 거버넌스·모니터링 제품(예: 데이터·모델 감시 기능을 가진 프로젝트)과 겹칠 수 있는 공용 라이브러리 후보.
- CLI 오류 규약(한 줄 문구 + 종료 코드 0/1/2)은 다른 CLI 도구에도 같은 규칙으로 쓸 수 있음.

### 사람이 정할 것
1. 푸시: 총괄 스크립트로 일반 푸시(이 커밋만 올라감, 원고 미커밋 변경은 그대로 남음).
2. 책 원고 미커밋 변경(3장·references.bib 삭제, 약 7,100줄 축약)을 커밋할지 되돌릴지 — 작성자 판단.
3. 라이선스: 코드(Apache-2.0)와 원고("All rights reserved")를 어떻게 나눌지.
4. 판매 형태: 책 단독 판매 + aigov 오픈소스 부록으로 갈지, aigov 를 별도 상품화할지.
5. 출판 방식·ISBN·가격.
6. 노트북의 BSL 패키지(sdv·alibi/alibi-detect) 제거·대체 여부.
7. `uv sync` 등 실제 설치와 CI 에 테스트 단계 추가.
8. 원고 폴더 보조 스크립트·`notebooks/*.json` 결과물 삭제 여부.
