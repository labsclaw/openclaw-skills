#!/usr/bin/env python3
"""ultra-models-skill (adaptacao Hermes) — auditar catalogos de modelos vs configuracao.

Fonte: labsclaw/openclaw-skills/ultra-models-skill (scripts PowerShell/OpenClaw).
Adaptado para Hermes: le ~/.hermes-like home (LOCALAPPDATA/hermes) — .env,
auth.json (credential pool) e config.yaml (fallback_providers) — em vez de
~/.openclaw/.env + openclaw.json.

Operacoes (espelham as originais):
  audit       — catalogo vivo vs fallback_providers do config.yaml (IDs mortos/novos)
  inventory   — inventario free por provider (openrouter :free, kilocode :free, NIM)
  health      — probe de auth + 1 chamada de cada provider configurado

Uso:
  python hermes_models.py audit
  python hermes_models.py inventory
  python hermes_models.py health

Regras herdadas da skill original (guardrails):
- credenciais nunca aparecem em output; so status.
- provider indisponivel/unauthenticated != modelo morto.
- nunca remover entries pagas de um audit free.
- evidencias com data.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

HERMES_HOME = os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes")
ENV_PATH = os.path.join(HERMES_HOME, ".env")
AUTH_PATH = os.path.join(HERMES_HOME, "auth.json")
CONFIG_PATH = os.path.join(HERMES_HOME, "config.yaml")

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# ---------- credenciais (nunca logadas) ----------

def env_keys():
    keys = {}
    try:
        with open(ENV_PATH, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^\s*([A-Z_0-9]+)\s*=\s*(.+)$", line)
                if m:
                    keys[m.group(1)] = m.group(2).strip()
    except FileNotFoundError:
        pass
    return keys


def pool_key(provider):
    """Key do credential_pool do auth.json (fallback se nao estiver no .env)."""
    try:
        with open(AUTH_PATH, encoding="utf-8") as f:
            d = json.load(f)
        for item in d.get("credential_pool", {}).get(provider, []):
            if isinstance(item, dict):
                v = item.get("api_key") or item.get("access_token")
                if isinstance(v, str) and v:
                    return v
    except Exception:
        pass
    return None


def key_for(provider):
    envmap = {
        "openrouter": "OPENROUTER_API_KEY",
        "kilocode": "KILOCODE_API_KEY",
        "opencode-zen": "OPENCODE_ZEN_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
        "typesafe": "TYPESAFE_API_KEY",
        "amd-radeon": "AMD_RADEON_API_KEY",
    }
    name = envmap.get(provider)
    k = env_keys().get(name) if name else None
    return k or pool_key(provider)


# ---------- http ----------

def http_json(url, key=None, timeout=45, method="GET", body=None):
    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


# ---------- catalogs ----------

def catalog_openrouter():
    st, d = http_json("https://openrouter.ai/api/v1/models")
    if st != 200:
        return "unavailable", []
    ids = [m.get("id", "") for m in d.get("data", [])]
    return "ok", ids


def catalog_kilocode():
    k = key_for("kilocode")
    if not k:
        return "unauthenticated", []
    st, d = http_json("https://api.kilo.ai/api/gateway/models", key=k)
    if st != 200:
        return ("unavailable" if st in (0, 500, 502, 503, 504) else "unauthenticated"), []
    data = d.get("data") or []
    ids = [m if isinstance(m, str) else m.get("id", "") for m in data]
    return "ok", ids


def catalog_nvidia():
    k = key_for("nvidia")
    if not k:
        return "unauthenticated", []
    st, d = http_json("https://integrate.api.nvidia.com/v1/models", key=k)
    if st != 200:
        return ("unavailable" if st in (0, 500, 502, 503, 504) else "unauthenticated"), []
    ids = [m.get("id", "") for m in (d.get("data") or [])]
    return "ok", ids


def catalog_zen():
    k = key_for("opencode-zen")
    if not k:
        return "unauthenticated", []
    st, d = http_json("https://opencode.ai/zen/v1/models", key=k)
    if st != 200:
        return ("unavailable" if st in (0, 500, 502, 503, 504) else "unauthenticated"), []
    data = d.get("data") or []
    ids = [m if isinstance(m, str) else m.get("id", "") for m in data]
    return "ok", ids




def catalog_amd():
    k = key_for("amd-radeon")
    if not k:
        return "unauthenticated", []
    st, d = http_json("https://developer.amd.com.cn/radeon/api/v1/models", key=k)
    if st != 200:
        return ("unavailable" if st in (0, 500, 502, 503, 504) else "unauthenticated"), []
    ids = [m.get("id", "") for m in (d.get("data") or [])]
    return "ok", ids


CATALOGS = {
    "openrouter": catalog_openrouter,
    "kilocode": catalog_kilocode,
    "nvidia": catalog_nvidia,
    "opencode-zen": catalog_zen,
    "amd-radeon": catalog_amd,
}


# ---------- config hermes ----------

def fallback_from_yaml():
    """fallback_providers do config.yaml — parse leve sem pyyaml."""
    entries = []
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return entries
    in_fb = False
    cur = {}
    for line in lines:
        if re.match(r"^fallback_providers:\s*$", line):
            in_fb = True
            continue
        if in_fb:
            if re.match(r"^\S", line):  # nova chave raiz -> fim
                if cur:
                    entries.append(cur)
                break
            m = re.match(r"^\s*-\s+provider:\s*(\S+)", line)
            if m:
                if cur:
                    entries.append(cur)
                cur = {"provider": m.group(1)}
                continue
            m = re.match(r"^\s+model:\s*\"?([^\"\n]+)\"?\s*$", line)
            if m and cur:
                cur["model"] = m.group(1).strip()
    if cur:
        entries.append(cur)
    return entries


def canonical(mid):
    """ID canonico (herdado do _shared.ps1): strip prefixo provider, :free, -free."""
    b = re.sub(r"^(openrouter|opencode|kilocode|nvidia|antigravity-proxy)/", "", mid)
    b = re.sub(r":free$", "", b)
    b = re.sub(r"-free$", "", b)
    b = re.sub(r"^deepseek-ai/", "", b)
    b = re.sub(r"^minimax/", "", b)
    return b


# ---------- operacoes ----------

def op_inventory():
    print(f"== Inventario de modelos free — {NOW} ==")
    # openrouter :free
    st, ids = catalog_openrouter()
    if st == "ok":
        frees = sorted(i for i in ids if i.endswith(":free"))
        print(f"\n[OpenRouter] {len(ids)} modelos totais, {len(frees)} :free:")
        for i in frees:
            print("  -", i)
    else:
        print(f"\n[OpenRouter] {st}")
    # kilocode :free
    st, ids = catalog_kilocode()
    if st == "ok":
        frees = sorted(set(i for i in ids if ":free" in i))
        print(f"\n[KiloCode] {len(ids)} modelos totais, {len(frees)} :free:")
        for i in frees:
            print("  -", i)
    else:
        print(f"\n[KiloCode] {st}")
    # nvidia (todos sao free-tier com conta dev — regra herdada da skill original)
    st, ids = catalog_nvidia()
    if st == "ok":
        print(f"\n[NVIDIA NIM] {len(ids)} modelos (free-tier com conta Developer; validar por probe)")
        chat_like = [i for i in ids if not any(x in i for x in ("embed", "riva", "nvclip", "neva", "guard", "safety", "parse", "detector", "calibration", "deplot", "kosmos", "vila"))]
        print(f"  (chat-like filtrado: {len(chat_like)} — lista completa via health/audit)")
    else:
        print(f"\n[NVIDIA NIM] {st}")
    # zen
    st, ids = catalog_zen()
    if st == "ok":
        print(f"\n[OpenCode Zen] {len(ids)} modelos")
    else:
        print(f"\n[OpenCode Zen] {st} (lembrete: free tier so dentro do opencode)")


def op_audit():
    print(f"== Audit fallback_providers vs catalogos vivos — {NOW} ==")
    fb = fallback_from_yaml()
    if not fb:
        print("nenhum fallback_providers no config.yaml (ou arquivo ausente)")
        return
    print(f"{len(fb)} entradas de fallback configuradas\n")

    by_prov = {}
    for e in fb:
        by_prov.setdefault(e["provider"], []).append(e.get("model", "?"))

    for prov, models in by_prov.items():
        cat = CATALOGS.get(prov)
        status, live = cat() if cat else ("unavailable", [])
        print(f"[{prov}] status={status}")
        if status == "unauthenticated":
            print("  (preservar entradas: sem credencial nao se declara modelo morto)\n")
            continue
        if status != "ok":
            print("  (preservar entradas: provider indisponivel)\n")
            continue
        live_canon = {canonical(m) for m in live}
        for m in models:
            c = canonical(m)
            state = "OK" if c in live_canon else "DEAD?(nao esta no catalogo vivo)"
            print(f"  {m:55s} {state}")
        print()


def op_health():
    print(f"== Health probe por provider — {NOW} ==")
    probes = {
        "openrouter": ("https://openrouter.ai/api/v1/chat/completions",
                       "minimax/minimax-m3.1-flash:free"),
        "kilocode": ("https://api.kilo.ai/api/gateway/chat/completions",
                     "minimax/minimax-m3.1-flash:free"),
        "nvidia": ("https://integrate.api.nvidia.com/v1/chat/completions",
                   "z-ai/glm-5.3"),
        "opencode-zen": ("https://opencode.ai/zen/v1/chat/completions", "jev-1.13-free"),
        "typesafe": ("https://api.typesafe.ai/v1/systemone", None),
    }
    for prov, (url, model) in probes.items():
        k = key_for(prov)
        if not k:
            print(f"[{prov}] unauthenticated (sem key no .env/pool)")
            continue
        t0 = time.time()
        if prov == "typesafe":
            st, d = http_json(url, key=k, method="POST", timeout=30,
                              body={"state": "probe", "model": "jev-latest",
                                    "questions": {"ok": {"type": "noul",
                                                         "instructions": "1 is 1"}}})
        else:
            st, d = http_json(url, key=k, method="POST", timeout=60,
                              body={"model": model,
                                    "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
                                    "max_tokens": 20})
        dt = time.time() - t0
        if st == 200:
            print(f"[{prov}] ok ({dt:.1f}s)")
        else:
            err = d.get("error", {})
            msg = err.get("message", err.get("detail", ""))[:60] if isinstance(err, dict) else str(err)[:60]
            print(f"[{prov}] FAIL http={st} ({dt:.1f}s) {msg}")


if __name__ == "__main__":
    op = sys.argv[1] if len(sys.argv) > 1 else "audit"
    {"audit": op_audit, "inventory": op_inventory, "health": op_health}.get(op, op_audit)()
