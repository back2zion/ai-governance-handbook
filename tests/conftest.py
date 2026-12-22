"""저장소 루트를 import 경로에 올려 core·aigov 를 설치 없이 테스트한다."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
