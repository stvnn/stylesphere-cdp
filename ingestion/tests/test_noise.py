import random

from stylesphere_gen.config import load_config
from stylesphere_gen.noise import PHONE_FORMATS, NoiseEngine, classify_phone, format_phone
from stylesphere_gen.verify import tol


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def engine(**over):
    cfg = load_config("ci").noise
    for rule, rate in over.items():
        cfg["rules"][rule]["rate"] = rate
    return NoiseEngine(random.Random(5), cfg)


def test_five_phone_formats_roundtrip():
    for f in PHONE_FORMATS:
        assert classify_phone(format_phone("+41791234567", f)) == f


def test_typo_is_one_character():
    eng = engine()
    for word in ("Mercier", "anna.mercier", "Schumacher", "Bühlmann"):
        for _ in range(200):
            assert lev(word, eng._typo(word)) == 1


def test_bad_domain_changes_domain_only():
    eng = engine(bad_domain=1.0, typo=0.0, mixed_case=0.0, extra_spaces=0.0)
    cfg = eng.rules
    cfg["empty"]["rates"]["email"] = 0.0
    out = eng.email("a.b@webmail.example")
    assert out.startswith("a.b@") and out != "a.b@webmail.example"


def test_rates_close_to_parameters(small):
    _, _, report = small
    for rule, per_field in report.items():
        for fld, s in per_field.items():
            n = s.get("eligible") or sum(v["applied"] for v in per_field.values())
            if n >= 100:
                assert abs(s["rate"] - s["target"]) <= tol(s["target"], n), (rule, fld, s)


def test_all_phone_values_use_a_known_format(small):
    _, t, _ = small
    values = [r["phone"] for r in t["pos_customers"] + t["support_contacts"] if r["phone"]]
    assert values and all(classify_phone(v) in PHONE_FORMATS for v in values)


def test_noise_is_applied_after_truth(small):
    """The truth table keeps the clean values, so noisy copies can be measured against it."""
    _, t, _ = small
    clean = {r["email"] for r in t["truth_person"]}
    seen = {r["email"] for r in t["web_customers"] if r["email"]}
    assert clean and seen - clean  # some copies differ from the truth
    assert all(e == e.lower() for e in clean)
