"""aigov CLI — 잘못된 입력은 스택트레이스 대신 알기 쉬운 오류와 종료 코드 2."""
import json
import sys
from pathlib import Path

import pytest

from aigov.__main__ import main

DATA = Path(__file__).resolve().parents[1] / "data"


def run(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["aigov", *argv])
    with pytest.raises(SystemExit) as exc:
        main()
    return exc.value.code


def test_check_detects_bias_in_sample(monkeypatch, capsys):
    code = run(monkeypatch, "check", "--data", str(DATA / "biased_hiring.csv"))
    assert code == 1
    assert "HIGH" in capsys.readouterr().out


def test_check_missing_sensitive_column_is_friendly(monkeypatch, capsys):
    code = run(monkeypatch, "check", "--data", str(DATA / "biased_hiring.csv"),
               "--sensitive", "race")
    out = capsys.readouterr()
    assert code == 2
    assert "Traceback" not in out.err
    assert "race" in out.out + out.err


def test_check_empty_csv_is_friendly(monkeypatch, capsys, tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    code = run(monkeypatch, "check", "--data", str(empty))
    assert code == 2
    assert "비어" in capsys.readouterr().err


def test_check_missing_file_exit_2(monkeypatch, capsys, tmp_path):
    code = run(monkeypatch, "check", "--data", str(tmp_path / "nope.csv"))
    assert code == 2
    assert "찾을 수 없습니다" in capsys.readouterr().err


def test_audit_bad_checklist_json_is_friendly(monkeypatch, capsys, tmp_path):
    bad = tmp_path / "c.json"
    bad.write_text("{not json")
    code = run(monkeypatch, "audit", "--checklist", str(bad))
    assert code == 2
    assert "JSON" in capsys.readouterr().err


def test_audit_unknown_checklist_key_is_friendly(monkeypatch, capsys, tmp_path):
    c = tmp_path / "c.json"
    c.write_text(json.dumps({"typo_key": True}), encoding="utf-8")
    code = run(monkeypatch, "audit", "--checklist", str(c))
    assert code == 2
    assert "typo_key" in capsys.readouterr().err


def test_drift_single_file_with_split_column(monkeypatch, capsys):
    # README 의 drifted_credit.csv 는 한 파일에 baseline/current 가 split 열로 나뉘어 있다
    code = run(monkeypatch, "drift", "--data", str(DATA / "drifted_credit.csv"),
               "--split-column", "split")
    out = capsys.readouterr().out
    assert code in (0, 1)
    assert "split" not in [l.split()[1] for l in out.splitlines()
                           if "PSI=" in l and len(l.split()) > 2]
    assert "PSI=" in out


def test_drift_requires_inputs(monkeypatch, capsys):
    code = run(monkeypatch, "drift")
    assert code == 2
