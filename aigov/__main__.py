"""
aigov CLI — AI 거버넌스 커맨드라인 도구

사용법:
  python -m aigov check  --data data.csv --sensitive gender
  python -m aigov drift  --baseline train.csv --current prod.csv
  python -m aigov drift  --data data.csv --split-column split
  python -m aigov audit  --output report.json

종료 코드: 0 = 기준 충족, 1 = 위험 감지, 2 = 입력 오류(파일·열·형식)
"""
import argparse
import sys

EXIT_INPUT_ERROR = 2


def _fail(message: str) -> None:
    """사용자 입력 오류: 스택트레이스 대신 한 줄 안내 후 종료 코드 2."""
    print(f"오류: {message}", file=sys.stderr)
    sys.exit(EXIT_INPUT_ERROR)


def _read_csv(path: str):
    """CSV 를 읽고, 흔한 실패를 알기 쉬운 문구로 바꾼다."""
    import pandas as pd
    try:
        return pd.read_csv(path)
    except FileNotFoundError:
        _fail(f"'{path}' 파일을 찾을 수 없습니다.")
    except IsADirectoryError:
        _fail(f"'{path}' 는 파일이 아니라 폴더입니다.")
    except pd.errors.EmptyDataError:
        _fail(f"'{path}' 파일이 비어 있습니다.")
    except pd.errors.ParserError as e:
        _fail(f"'{path}' 를 CSV 로 읽지 못했습니다(줄마다 열 개수가 같은지 확인): {e}")
    except UnicodeDecodeError:
        _fail(f"'{path}' 의 글자 인코딩을 읽지 못했습니다. UTF-8 로 저장해 주십시오.")


def cmd_check(args):
    """공정성 진단 실행."""
    import pandas as pd
    import numpy as np
    from core.fairness import FairnessAuditor

    print(f"\n[aigov check] 공정성 진단 시작")
    print(f"  데이터: {args.data}")
    print(f"  민감 속성: {args.sensitive}\n")

    df = _read_csv(args.data)

    missing = [c for c in (args.sensitive, args.target, args.pred) if c not in df.columns]
    if missing:
        _fail(f"열 {', '.join(missing)} 이(가) 없습니다. 파일에 있는 열: "
              f"{', '.join(map(str, df.columns))} "
              "(--sensitive / --target / --pred 로 열 이름을 지정하십시오)")

    y_true = df[args.target].values
    y_pred = df[args.pred].values

    auditor = FairnessAuditor(sensitive_attribute=args.sensitive,
                              model_name=args.model_name or args.data)
    try:
        report = auditor.audit(df, y_true, y_pred)
    except ValueError as e:
        _fail(str(e))
    print(report.summary())

    if args.output:
        import json
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump({
                "model": report.model_name,
                "sensitive_attr": report.sensitive_attr,
                "dpr": report.demographic_parity_ratio,
                "eod": report.equal_opportunity_diff,
                "risk_level": report.risk_level,
                "recommendations": report.recommendations,
            }, f, ensure_ascii=False, indent=2)
        print(f"\n결과 저장: {args.output}")

    sys.exit(0 if report.risk_level == "LOW" else 1)


def cmd_drift(args):
    """드리프트 감지 실행."""
    import pandas as pd
    from core.drift import DriftDetector

    if args.data:
        if not args.split_column:
            _fail("--data 를 쓸 때는 --split-column 으로 기준/현재를 나누는 열을 지정하십시오.")
        df = _read_csv(args.data)
        col = args.split_column
        if col not in df.columns:
            _fail(f"'{col}' 열이 없습니다. 파일에 있는 열: {', '.join(map(str, df.columns))}")
        labels = set(df[col].dropna().astype(str))
        for name in (args.baseline_value, args.current_value):
            if name not in labels:
                _fail(f"'{col}' 열에 '{name}' 값이 없습니다. 있는 값: {', '.join(sorted(labels))}")
        baseline = df[df[col].astype(str) == args.baseline_value].drop(columns=[col])
        current = df[df[col].astype(str) == args.current_value].drop(columns=[col])
        print(f"\n[aigov drift] 드리프트 감지 시작")
        print(f"  데이터: {args.data} ({col}={args.baseline_value} → {args.current_value})\n")
    elif args.baseline and args.current:
        print(f"\n[aigov drift] 드리프트 감지 시작")
        print(f"  기준 데이터: {args.baseline}")
        print(f"  현재 데이터: {args.current}\n")
        baseline = _read_csv(args.baseline)
        current = _read_csv(args.current)
    else:
        _fail("--baseline 과 --current 를 함께 주거나, --data 와 --split-column 을 주십시오.")

    detector = DriftDetector(baseline)
    try:
        reports = detector.detect(current)
    except ValueError as e:
        _fail(str(e))
    detector.print_summary(reports)

    drifted = [r for r in reports if r.status == "drift"]
    sys.exit(1 if drifted else 0)


def cmd_audit(args):
    """거버넌스 감사 리포트 생성."""
    from core.audit import GovernanceAuditor

    print(f"\n[aigov audit] 거버넌스 감사 시작")
    model_name = args.model_name or "Unknown"
    auditor = GovernanceAuditor(model_name, auditor_name="aigov-cli")

    manual = {}
    if args.checklist:
        import json
        try:
            with open(args.checklist, encoding="utf-8") as f:
                manual = json.load(f)
        except FileNotFoundError:
            _fail(f"'{args.checklist}' 파일을 찾을 수 없습니다.")
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            _fail(f"'{args.checklist}' 가 올바른 JSON 이 아닙니다: {e}")

    try:
        record = auditor.audit(manual_checks=manual)
    except ValueError as e:
        _fail(str(e))

    print(f"  감사 ID   : {record.audit_id}")
    print(f"  모델명    : {record.model_name}")
    print(f"  점수      : {record.score:.1%}")
    print(f"  위험 등급 : {record.risk_level}")
    if record.findings:
        print(f"\n미충족 항목 ({len(record.findings)}개):")
        for f in record.findings:
            print(f"  ✗ {f}")
    if record.recommendations:
        print(f"\n권고 사항:")
        for r in record.recommendations:
            print(f"  → {r}")

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(record.to_json())
        print(f"\n리포트 저장: {args.output}")

    sys.exit(0 if record.passed() else 1)


def main():
    parser = argparse.ArgumentParser(
        prog="aigov",
        description="AI Governance Handbook CLI — 공정성·드리프트·감사 도구"
    )
    sub = parser.add_subparsers(dest="command")

    # check 서브커맨드
    p_check = sub.add_parser("check", help="공정성 진단 (Fairness Audit)")
    p_check.add_argument("--data", required=True, help="데이터 CSV 경로")
    p_check.add_argument("--sensitive", default="gender", help="민감 속성 컬럼명")
    p_check.add_argument("--target", default="label", help="정답 레이블 컬럼명")
    p_check.add_argument("--pred", default="prediction", help="예측값 컬럼명")
    p_check.add_argument("--model-name", help="모델 이름 (보고서용)")
    p_check.add_argument("--output", help="결과 JSON 저장 경로")

    # drift 서브커맨드
    p_drift = sub.add_parser("drift", help="드리프트 감지 (Data Drift Detection)")
    p_drift.add_argument("--baseline", help="기준 데이터 CSV")
    p_drift.add_argument("--current", help="현재 데이터 CSV")
    p_drift.add_argument("--data", help="기준·현재가 한 파일에 있는 CSV (--split-column 과 함께)")
    p_drift.add_argument("--split-column", help="기준/현재를 나누는 열 이름 (예: split)")
    p_drift.add_argument("--baseline-value", default="baseline", help="기준 행의 값 (기본: baseline)")
    p_drift.add_argument("--current-value", default="current", help="현재 행의 값 (기본: current)")

    # audit 서브커맨드
    p_audit = sub.add_parser("audit", help="거버넌스 종합 감사 리포트")
    p_audit.add_argument("--model-name", help="모델 이름")
    p_audit.add_argument("--checklist", help="수동 체크리스트 JSON 파일")
    p_audit.add_argument("--output", help="감사 리포트 저장 경로")

    args = parser.parse_args()

    if args.command == "check":
        cmd_check(args)
    elif args.command == "drift":
        cmd_drift(args)
    elif args.command == "audit":
        cmd_audit(args)
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
