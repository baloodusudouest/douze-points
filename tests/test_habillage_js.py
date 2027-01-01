"""1.51 : les tests de frontend/src/lib/habillage.js et de la carte de 2021 (node --test)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_habillage_js():
    r = subprocess.run(["node", "--test", *(str(RACINE / "frontend/src/lib" / f) for f in ("habillage.test.mjs", "mondes/capitales.test.mjs", "visite.test.mjs", "demoInvite.test.mjs", "spectacles/spectacles.test.mjs", "spectacles/invite.test.mjs", "spectacles/lot-et-garonne/carte.test.mjs", "arrivees/temps.test.mjs", "sachet.test.mjs"))],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "# fail 0" in r.stdout
