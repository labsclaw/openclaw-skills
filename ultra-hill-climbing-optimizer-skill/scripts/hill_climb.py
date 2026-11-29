#!/usr/bin/env python3
"""Harness agnóstico de hill-climbing.

Não sabe nada do seu domínio: você passa um "runner" (qualquer comando que
imprima um número na última linha, ou um callable Python) e ele:

  1. mede o baseline,
  3. intercala controle/candidato/controle (3 runs cada, ≥6 amostras internas),
  4. calcula mediana e bootstrap 95% CI da razão median(B)/median(A),
  5. escreve uma linha no ledger.jsonl,
  6. diz o veredito (keep/reject/void) e salva best-config.json.

Uso:
    # runner = comando shell que imprime o valor
    python hill_climb.py --baseline "python bench.py --cfg base" \
                         --candidate "python bench.py --cfg cand" \
                         --lower-is-better --ledger ledger.jsonl

    # runner = função Python (mais preciso, sem parsing de stdout)
    python hill_climb.py --baseline-fn mymod:run_base --candidate-fn mymod:run_cand

Exit codes: 0 ok | 2 erro de entrada | 3 baseline/candidato inválidos.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DEFAULT_SAMPLES = 6
DEFAULT_ROUNDS = 3          # controle/candidato/controle, repetido N vezes
REGRESSION_TOL = 0.03       # 3%


# ── runners ────────────────────────────────────────────────────────
def run_cmd(spec: str) -> float:
    """Executa um comando e lê o número da última linha não-vazia."""
    p = subprocess.run(spec, shell=True, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError("runner falhou (exit %d): %s"
                           % (p.returncode, (p.stderr or "")[:200]))
    for line in reversed([l.strip() for l in (p.stdout or "").splitlines() if l.strip()]):
        try:
            return float(line.split()[-1])
        except (ValueError, IndexError):
            continue
    raise RuntimeError("nenhum número na saída do runner")


def load_fn(spec: str):
    """'modulo:func' -> callable."""
    mod_name, _, fn_name = spec.partition(":")
    if not fn_name:
        raise ValueError("use formato modulo:func")
    import importlib
    mod = importlib.import_module(mod_name)
    return getattr(mod, fn_name)


# ── estatística ────────────────────────────────────────────────────
def bootstrap_ci_ratio(a, b, iters=2000, seed=7):
    """CI 95% da razão median(B)/median(A) por reamostragem."""
    rng = random.Random(seed)
    ratios = []
    for _ in range(iters):
        ra = [a[rng.randrange(len(a))] for _ in range(len(a))]
        rb = [b[rng.randrange(len(b))] for _ in range(len(b))]
        ma, mb = statistics.median(ra), statistics.median(rb)
        if ma == 0:
            continue
        ratios.append(mb / ma)
    if not ratios:
        return (None, None)
    ratios.sort()
    lo = ratios[int(0.025 * len(ratios))]
    hi = ratios[int(0.975 * len(ratios)) - 1]
    return (lo, hi)


def summarize(vals):
    return {
        "n": len(vals),
        "median": round(statistics.median(vals), 6),
        "min": round(min(vals), 6),
        "max": round(max(vals), 6),
        "stdev": round(statistics.pstdev(vals), 6) if len(vals) > 1 else 0.0,
    }


# ── loop ───────────────────────────────────────────────────────────
def collect(fn, n_samples: int, label: str):
    vals = []
    for i in range(n_samples):
        v = fn()
        vals.append(float(v))
        print("    %s amostra %d/%d -> %.6f" % (label, i + 1, n_samples, v))
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", help="comando do baseline")
    ap.add_argument("--candidate", help="comando do candidato")
    ap.add_argument("--baseline-fn", help="modulo:func do baseline")
    ap.add_argument("--candidate-fn", help="modulo:func do candidato")
    ap.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    ap.add_argument("--rounds", type=int, default=DEFAULT_ROUNDS)
    ap.add_argument("--lower-is-better", action="store_true")
    ap.add_argument("--tolerance", type=float, default=REGRESSION_TOL)
    ap.add_argument("--ledger", default="ledger.jsonl")
    ap.add_argument("--best", default="best-config.json")
    ap.add_argument("--label", default="exp")
    args = ap.parse_args()

    if bool(args.baseline) == bool(args.baseline_fn):
        print("ERRO: informe --baseline OU --baseline-fn (exatamente um de cada)",
              file=sys.stderr)
        return 2
    if bool(args.candidate) == bool(args.candidate_fn):
        print("ERRO: informe --candidate OU --candidate-fn", file=sys.stderr)
        return 2

    base_fn = (lambda: run_cmd(args.baseline)) if args.baseline \
        else load_fn(args.baseline_fn)
    cand_fn = (lambda: run_cmd(args.candidate)) if args.candidate \
        else load_fn(args.candidate_fn)

    print("Hill-climb: %s | amostras/run=%d | rodadas=%d | %s"
          % (args.label, args.samples, args.rounds,
             "menor é melhor" if args.lower_is_better else "maior é melhor"))
    print()

    base_all, cand_all = [], []
    for r in range(args.rounds):
        print("  rodada %d/%d" % (r + 1, args.rounds))
        base_all += collect(base_fn, args.samples, "controle")
        cand_all += collect(cand_fn, args.samples, "candidato")
        base_all += collect(base_fn, args.samples, "controle")
        print()

    if not base_all or not cand_all:
        print("ERRO: coletas vazias", file=sys.stderr)
        return 3

    sb, sc = summarize(base_all), summarize(cand_all)
    lo, hi = bootstrap_ci_ratio(base_all, cand_all)
    ratio = sc["median"] / sb["median"] if sb["median"] else None

    improved = ratio is not None and (
        (ratio > 1.0 and not args.lower_is_better) or
        (ratio < 1.0 and args.lower_is_better))
    ci_ok = (lo is not None and hi is not None) and (
        (lo > 1.0 and not args.lower_is_better) or
        (hi < 1.0 and args.lower_is_better))

    if ratio is None:
        verdict, reason = "void", "mediana do baseline é zero"
    elif ci_ok and improved:
        verdict = "keep"
        reason = "ganho %.1f%% com CI95%% [%.3f, %.3f] fora de 1.0" % (
            (ratio - 1) * 100 if not args.lower_is_better else (1 - ratio) * 100, lo, hi)
    elif improved and not ci_ok:
        verdict = "reject"
        reason = "melhora aparente (%.3f) mas CI95%% [%.3f, %.3f] cruza 1.0 - não é ganho" % (
            ratio, lo, hi)
    else:
        verdict = "reject"
        reason = "sem melhora (razão %.3f)" % ratio

    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "label": args.label,
        "baseline": sb, "candidate": sc,
        "ratio_median_b_over_a": round(ratio, 6) if ratio else None,
        "ci95": [round(lo, 6) if lo else None, round(hi, 6) if hi else None],
        "lower_is_better": args.lower_is_better,
        "verdict": verdict, "reason": reason,
    }
    with open(args.ledger, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    if verdict == "keep":
        with open(args.best, "w", encoding="utf-8") as f:
            json.dump({"label": args.label, "candidate": sc,
                       "ratio": round(ratio, 6), "ci95": [lo, hi],
                       "ts": entry["ts"]}, f, ensure_ascii=False, indent=2)

    print("  baseline : %s" % json.dumps(sb))
    print("  candidato: %s" % json.dumps(sc))
    print("  razão median(B)/median(A): %s | CI95%% [%s, %s]"
          % (round(ratio, 4) if ratio else None,
             round(lo, 4) if lo else None, round(hi, 4) if hi else None))
    print("  VEREDITO: %s — %s" % (verdict.upper(), reason))
    print("  ledger: %s" % args.ledger)
    return 0


if __name__ == "__main__":
    sys.exit(main())