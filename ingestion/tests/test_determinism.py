import json
import subprocess
import sys
from pathlib import Path

from stylesphere_gen.config import load_config
from stylesphere_gen.generate import generate
from stylesphere_gen.writer import write_all


def test_same_seed_same_files(tmp_path):
    cfg = load_config("ci", customers=150)
    manifests = []
    for i in range(2):
        tables, report = generate(cfg)
        manifests.append(write_all(cfg, tables, report, tmp_path / f"run{i}"))
    assert manifests[0] == manifests[1]


def test_other_seed_other_data(tmp_path):
    a = load_config("ci", seed=1, customers=150)
    b = load_config("ci", seed=2, customers=150)
    ma = write_all(a, *generate(a), tmp_path / "a")
    mb = write_all(b, *generate(b), tmp_path / "b")
    assert ma["tables"]["web_customers"]["sha256"] != mb["tables"]["web_customers"]["sha256"]


def test_same_output_across_processes(tmp_path):
    """Python string hashing is randomised per process. The output must not depend on it."""
    hashes = []
    for seed in ("1", "2"):
        out = tmp_path / f"p{seed}"
        subprocess.run(
            [sys.executable, "-m", "stylesphere_gen", "generate", "--profile", "ci", "--customers", "120",
             "--out", str(out)],
            check=True, capture_output=True, env={"PYTHONHASHSEED": seed, "PATH": ""},
        )
        hashes.append(json.loads((Path(out) / "manifest.json").read_text())["tables"])
    assert hashes[0] == hashes[1]
