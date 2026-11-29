#!/usr/bin/env python3
"""Comparador exploratório A/B/A, Python 3.10+, somente biblioteca padrão.

Cada comando autorizado deve imprimir UM escalar positivo finito na última
linha não vazia. Não aplica configurações, não promove um vencedor, não verifica
qualidade/ambiente nem faz inferência por conta própria. Veja SKILL.md.
Exit: 0 comparação completa | 2 entrada inválida | 3 experimento void.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import time
import uuid


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError("métrica deve ser finita e estritamente positiva")
    return number


def run_cmd(command, timeout=60.0):
    # O shell é explícito: somente comandos previamente inspecionados/autorizados.
    process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, encoding="utf-8",
                               errors="replace", start_new_session=os.name != "nt")
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           capture_output=True, timeout=10, check=False)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.kill()
        process.communicate(timeout=10)
        raise RuntimeError("runner excedeu timeout; tentativa invalidada") from None
    if process.returncode:
        # Não copiar stdout/stderr arbitrários para ledger ou contexto do agente.
        raise RuntimeError(f"runner falhou: exit {process.returncode}")
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if not lines:
        raise ValueError("runner não produziu métrica")
    return positive(lines[-1])


def summarize(values):
    return {"n": len(values), "median": statistics.median(values),
            "min": min(values), "max": max(values)}


def bootstrap_ci_ratio(ratios, iterations=2000, seed=7):
    """Percentil bootstrap da mediana de razões por bloco A/B/A.

    Reamostra blocos, não amostras internas como repetições independentes.
    Intervalo aproximado exploratório, não garantia de cobertura/causalidade.
    """
    rng = random.Random(seed)
    estimates = sorted(statistics.median(rng.choices(ratios, k=len(ratios)))
                       for _ in range(iterations))
    return [estimates[int(.025 * iterations)], estimates[int(.975 * iterations) - 1]]


def evaluate(blocks, lower_is_better):
    ratios = []
    for block in blocks:
        before, candidate, after = [statistics.median(block[key])
                                     for key in ("before", "candidate", "after")]
        # Comparar com o controle mais difícil de superar preserva ambos vizinhos.
        reference = min(before, after) if lower_is_better else max(before, after)
        ratios.append(positive(candidate / reference))
    ci = bootstrap_ci_ratio(ratios)
    wins = all(r < 1 for r in ratios) if lower_is_better else all(r > 1 for r in ratios)
    ci_favorable = ci[1] < 1 if lower_is_better else ci[0] > 1
    verdict = "keep" if wins and ci_favorable else "reject"
    return {"ratio_median_b_over_neighbor": statistics.median(ratios),
            "block_ratios": ratios, "ci95_exploratory": ci, "verdict": verdict,
            "reason": ("sinal exploratório favorável em todos os blocos; qualificação pendente"
                       if verdict == "keep" else
                       "ganho não demonstrado contra ambos controles de todos os blocos"),
            "qualified": False}


def collect(command, samples, timeout):
    return [run_cmd(command, timeout) for _ in range(samples)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=60.0, help="segundos por comando")
    parser.add_argument("--lower-is-better", action="store_true")
    parser.add_argument("--ledger", default="ledger.jsonl")
    parser.add_argument("--result", help="recibo individual novo; nunca sobrescreve arquivo existente")
    parser.add_argument("--label", default="exp")
    args = parser.parse_args(argv)
    if args.samples < 6 or args.rounds < 3:
        parser.error("exige ao menos 6 amostras por coleta e 3 blocos A/B/A")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout deve ser positivo e finito")
    ledger = Path(args.ledger).resolve()
    result = Path(args.result).resolve() if args.result else None
    if result and (result == ledger or result.exists()):
        parser.error("result precisa ser caminho novo e diferente do ledger")
    entry = {"schemaVersion": 1, "id": str(uuid.uuid4()),
             "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "label": args.label,
             "commands": {"baseline": args.baseline, "candidate": args.candidate},
             "cwd": str(Path.cwd()), "samples": args.samples, "rounds": args.rounds,
             "timeout_seconds": args.timeout, "lower_is_better": args.lower_is_better,
             "blocks": [], "qualified": False}
    started = time.monotonic()
    try:
        for _ in range(args.rounds):
            block = {}
            entry["blocks"].append(block)
            for label, command in (("before", args.baseline), ("candidate", args.candidate),
                                   ("after", args.baseline)):
                block[label] = collect(command, args.samples, args.timeout)
        entry.update(evaluate(entry["blocks"], args.lower_is_better))
        exit_code = 0
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        entry.update(verdict="void", reason=str(error), qualified=False)
        exit_code = 3
    entry["elapsed_seconds"] = time.monotonic() - started
    # allow_nan=False faz qualquer inconsistência numérica falhar explicitamente.
    serialized = json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n"
    # Um experimento por processo/ledger. Coordenação de concorrência é externa.
    with ledger.open("a", encoding="utf-8") as stream:
        stream.write(serialized)
    if result:
        with result.open("x", encoding="utf-8") as stream:
            stream.write(serialized)
    print(json.dumps({key: entry[key] for key in ("id", "verdict", "reason", "qualified")},
                     ensure_ascii=False, allow_nan=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
