"""DriftDetector 데이터 검증 — 결측치와 열 불일치."""
import numpy as np
import pandas as pd
import pytest

from core.drift import DriftDetector


def test_identical_distribution_is_stable():
    base = pd.DataFrame({"x": np.arange(100, dtype=float)})
    reports = DriftDetector(base).detect(base.copy())
    assert reports[0].status == "stable"


def test_missing_values_do_not_fake_drift():
    # 분포는 같고 결측만 섞였는데 PSI 가 튀면 오탐이다(비율 분모에 NaN 이 들어감)
    base = pd.DataFrame({"x": np.arange(100, dtype=float)})
    cur = pd.DataFrame({"x": np.concatenate([np.arange(100, dtype=float),
                                             np.full(100, np.nan)])})
    reports = DriftDetector(base).detect(cur)
    assert reports[0].psi < 0.1
    assert reports[0].status == "stable"


def test_no_common_numeric_features_is_error():
    # 비교할 열이 하나도 없는데 "드리프트 없음"으로 통과시키면 안 된다
    base = pd.DataFrame({"a": [1.0, 2.0, 3.0]})
    cur = pd.DataFrame({"b": [1.0, 2.0, 3.0]})
    with pytest.raises(ValueError, match="비교할 수치형 열"):
        DriftDetector(base).detect(cur)


def test_non_numeric_current_column_is_clear_error():
    base = pd.DataFrame({"a": [1.0, 2.0, 3.0]})
    cur = pd.DataFrame({"a": ["x", "y", "z"]})
    with pytest.raises(ValueError, match="'a'.*숫자"):
        DriftDetector(base).detect(cur)
