"""FairnessAuditor 데이터 검증."""
import numpy as np
import pandas as pd
import pytest

from core.fairness import FairnessAuditor


def _df():
    return pd.DataFrame({"gender": ["f", "f", "m", "m"]})


def test_basic_ratio():
    y_true = np.array([1, 0, 1, 0])
    y_pred = np.array([1, 0, 1, 1])
    report = FairnessAuditor(sensitive_attribute="gender").audit(_df(), y_true, y_pred)
    assert report.demographic_parity_ratio == 0.5
    assert report.risk_level == "MEDIUM"


def test_length_mismatch_rejected():
    with pytest.raises(ValueError, match="행 수"):
        FairnessAuditor(sensitive_attribute="gender").audit(
            _df(), np.array([1, 0, 1]), np.array([1, 0, 1, 1]))


def test_non_binary_labels_rejected():
    with pytest.raises(ValueError, match="0 또는 1"):
        FairnessAuditor(sensitive_attribute="gender").audit(
            _df(), np.array(["yes", "no", "yes", "no"]), np.array([1, 0, 1, 1]))


def test_missing_sensitive_values_not_silently_dropped():
    # 민감 속성이 비어 있는 행이 조용히 빠지면 결과가 왜곡된다
    df = pd.DataFrame({"gender": ["f", None, "m", "m"]})
    with pytest.raises(ValueError, match="비어 있는 행 1개"):
        FairnessAuditor(sensitive_attribute="gender").audit(
            df, np.array([1, 0, 1, 0]), np.array([1, 0, 1, 1]))
