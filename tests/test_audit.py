"""GovernanceAuditor 입력 검증 — 체크리스트 JSON 은 사용자가 손으로 쓰는 데이터다."""
import pytest

from core.audit import GovernanceAuditor


def test_all_checks_true_passes():
    auditor = GovernanceAuditor("m", "a")
    record = auditor.audit(manual_checks={k: True for k in auditor.CHECKLIST})
    assert record.score == 1.0
    assert record.risk_level == "LOW"
    assert record.passed()


def test_unknown_check_key_is_clear_value_error():
    # 오타 키가 KeyError 스택트레이스로 터지거나 점수 분모를 늘리면 안 된다
    auditor = GovernanceAuditor("m", "a")
    with pytest.raises(ValueError, match="알 수 없는 체크 항목.*model_crad_exists"):
        auditor.audit(manual_checks={"model_crad_exists": True})


def test_non_bool_check_value_is_rejected():
    # "no" 같은 문자열이 sum() 에서 TypeError 를 내거나 1 은 참으로 몰래 세면 안 된다
    auditor = GovernanceAuditor("m", "a")
    with pytest.raises(ValueError, match="true 또는 false"):
        auditor.audit(manual_checks={"pii_anonymized": "no"})


def test_score_denominator_is_checklist_size():
    auditor = GovernanceAuditor("m", "a")
    record = auditor.audit(manual_checks={"pii_anonymized": True})
    assert len(record.checks) == len(GovernanceAuditor.CHECKLIST)
    assert record.score == round(1 / len(GovernanceAuditor.CHECKLIST), 3)
