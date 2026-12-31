"""Realistic noise, applied to each source copy after the ground truth exists."""

from __future__ import annotations

import random
from collections import defaultdict

from .util import split_phone

KEYBOARD = {
    "q": "wa", "w": "qes", "e": "wrd", "r": "etf", "t": "ryg", "y": "tuh", "u": "yij",
    "i": "uok", "o": "ipl", "p": "ol", "a": "qsz", "s": "awdx", "d": "serfc", "f": "drtgv",
    "g": "ftyhb", "h": "gyujn", "j": "huikm", "k": "jiol", "l": "kop", "z": "asx",
    "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn", "n": "bhjm", "m": "njk",
}

PHONE_FORMATS = ("intl_spaced", "national_compact", "intl_00", "national_dashes", "national_parens")


def format_phone(e164: str, fmt: str) -> str:
    n = split_phone(e164)  # 9 digits, e.g. 791234567
    a, b, c, d = n[0:2], n[2:5], n[5:7], n[7:9]
    if fmt == "intl_spaced":
        return f"+41 {a} {b} {c} {d}"
    if fmt == "national_compact":
        return f"0{n}"
    if fmt == "intl_00":
        return f"0041{n}"
    if fmt == "national_dashes":
        return f"0{a}-{b}-{c}-{d}"
    if fmt == "national_parens":
        return f"(0{a}) {b} {c} {d}"
    raise ValueError(fmt)


def classify_phone(value: str) -> str | None:
    """Inverse of format_phone, used by the verification step."""
    v = value
    if v.strip() != v:
        v = v.strip()
    if v.startswith("+41 "):
        return "intl_spaced"
    if v.startswith("0041"):
        return "intl_00"
    if v.startswith("("):
        return "national_parens"
    if "-" in v:
        return "national_dashes"
    if v.startswith("0") and v.isdigit():
        return "national_compact"
    return None


class NoiseEngine:
    def __init__(self, rng: random.Random, cfg: dict):
        self.rng = rng
        self.rules = cfg["rules"]
        self.formats = list(cfg["phone_formats"])
        # stats[(rule, field)] = [eligible, applied]
        self.stats: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])

    # ---- helpers -------------------------------------------------------
    def _hit(self, rule: str, kind: str) -> bool:
        spec = self.rules[rule]
        if kind not in spec["fields"]:
            return False
        s = self.stats[(rule, kind)]
        s[0] += 1
        if self.rng.random() < spec["rate"]:
            s[1] += 1
            return True
        return False

    def _empty(self, kind: str) -> bool:
        rate = self.rules["empty"]["rates"].get(kind)
        if rate is None:
            return False
        s = self.stats[("empty", kind)]
        s[0] += 1
        if self.rng.random() < rate:
            s[1] += 1
            return True
        return False

    def _typo(self, s: str) -> str:
        letters = [i for i, ch in enumerate(s) if ch.isalpha()]
        if not letters:
            return s
        for _ in range(8):
            i = self.rng.choice(letters)
            ch = s[i]
            op = self.rng.choice(("delete", "insert", "substitute"))
            if op == "delete" and len(letters) > 3:
                t = s[:i] + s[i + 1:]
            elif op == "insert":
                t = s[:i] + ch + s[i:]
            elif op == "substitute":
                near = KEYBOARD.get(ch.lower(), "")
                repl = self.rng.choice(near) if near else self.rng.choice("aeiounrst")
                repl = repl.upper() if ch.isupper() else repl
                t = s[:i] + repl + s[i + 1:]
            else:
                continue
            if t != s:
                return t
        return s

    def _mix_case(self, s: str, kind: str) -> str:
        for _ in range(6):
            if kind == "email":
                op = self.rng.choice(("upper", "capitalize", "random"))
            else:
                op = self.rng.choice(("upper", "lower", "random"))
            if op == "upper":
                t = s.upper()
            elif op == "lower":
                t = s.lower()
            elif op == "capitalize":
                t = s[:1].upper() + s[1:]
            else:
                t = "".join(c.upper() if self.rng.random() < 0.5 else c.lower() for c in s)
            if t != s:
                return t
        return s

    def _spaces(self, s: str) -> str:
        op = self.rng.choice(("lead", "trail", "double"))
        if op == "lead":
            return " " + s
        if op == "trail" or " " not in s:
            return s + " "
        return s.replace(" ", "  ", 1)

    @staticmethod
    def _bad_domain_variants(domain: str) -> list[str]:
        out = []
        if "." in domain:
            out.append(domain.replace(".", "", 1))  # missing dot
        label, _, rest = domain.partition(".")
        for i in range(len(label) - 1):
            if label[i] != label[i + 1]:
                swapped = label[:i] + label[i + 1] + label[i] + label[i + 2:]
                out.append(swapped + "." + rest if rest else swapped)
        return out

    # ---- public API ----------------------------------------------------
    def name(self, value: str) -> str:
        v = value
        if self._hit("typo", "name"):
            v = self._typo(v)
        if self._hit("mixed_case", "name"):
            v = self._mix_case(v, "name")
        if self._hit("extra_spaces", "name"):
            v = self._spaces(v)
        return v

    def email(self, value: str) -> str | None:
        if self._empty("email"):
            return None
        local, _, domain = value.partition("@")
        if self._hit("typo", "email"):
            local = self._typo(local)
        if self._hit("bad_domain", "email"):
            variants = self._bad_domain_variants(domain)
            if variants:
                domain = self.rng.choice(variants)
        v = f"{local}@{domain}"
        if self._hit("mixed_case", "email"):
            v = self._mix_case(v, "email")
        if self._hit("extra_spaces", "email"):
            v = self._spaces(v)
        return v

    def phone(self, e164: str) -> str | None:
        if self._empty("phone"):
            return None
        fmt = self.rng.choice(self.formats)
        self.stats[("phone_format", fmt)][0] += 1
        self.stats[("phone_format", fmt)][1] += 1
        v = format_phone(e164, fmt)
        if self._hit("extra_spaces", "phone"):
            v = self._spaces(v)
        return v

    # ---- report --------------------------------------------------------
    def report(self) -> dict:
        out: dict = {}
        for (rule, kind), (eligible, applied) in sorted(self.stats.items()):
            if rule == "phone_format":
                target = 1 / len(self.formats)
                total = sum(v[1] for (r, _), v in self.stats.items() if r == "phone_format")
                out.setdefault("phone_format", {})[kind] = {
                    "applied": applied,
                    "rate": round(applied / total, 4) if total else 0.0,
                    "target": round(target, 4),
                }
                continue
            if rule == "empty":
                target = self.rules["empty"]["rates"][kind]
            else:
                target = self.rules[rule]["rate"]
            out.setdefault(rule, {})[kind] = {
                "eligible": eligible,
                "applied": applied,
                "rate": round(applied / eligible, 4) if eligible else 0.0,
                "target": target,
            }
        return out
