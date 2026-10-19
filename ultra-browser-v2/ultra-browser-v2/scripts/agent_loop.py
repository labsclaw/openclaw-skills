#!/usr/bin/env python3
"""ultra-browser-v2 — agent loop: snapshot indexado -> decisao (1 acao JSON) -> exec -> verifier.

Motores de decisao (--engine):
  typesafe  — JEV (TypeSafe System One): Choice heads operation+target em 1 request (~0.5s). Tier 1. (default se TYPESAFE_API_KEY)
  opencode  — opencode CLI free models (mimo/big-pickle/deepseek): 25-55s/decisao. Tier 2.
Uso:
  python agent_loop.py --url http://... --goal "..." --engine typesafe
                     [--model opencode/mimo-v2.6-flash-free] [--max-steps 10]
                     [--verify "text_contains:OK:"] [--record]
"""
import argparse, json, os, re, subprocess, sys, time

HARNESS = os.environ.get(
    "BROWSER_HARNESS",
    r"C:\Users\ClawLabs\AppData\Local\hermes\installs\bde0425e6fa3eeac\environments"
    r"\19338042a70945f794a89da1de5408f4\venv\Scripts\browser-harness.exe")
OC_BIN = os.environ.get(
    "OPENCODE_BIN",
    r"C:\Users\ClawLabs\AppData\Roaming\npm\node_modules\opencode-ai\bin\opencode.exe")

SNAPSHOT_JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshot.js")


def harness(code: str, timeout=90):
    """Executa bloco python no browser-harness (daemon persistente, Chrome real)."""
    try:
        p = subprocess.run([HARNESS], input=code, capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace")
        return {"out": p.stdout, "err": p.stderr, "rc": p.returncode}
    except subprocess.TimeoutExpired as e:
        return {"out": (e.stdout or ""), "err": "TIMEOUT", "rc": 124}


def snapshot():
    """Snapshot atômico via snapshot.js."""
    with open(SNAPSHOT_JS_PATH, encoding="utf-8") as f:
        snap_js = f.read().strip()
        if snap_js.endswith(")()"):  # IIFE -> passar como expressao
            snap_js = snap_js[:-3]  # remove ")()" final... nao: mantenha; js() aceita IIFE
    # browser-harness js() aceita IIFE diretamente
    with open(SNAPSHOT_JS_PATH, encoding="utf-8") as f:
        expr = f.read()
    r = harness(f"print(js({json.dumps(expr)}))")
    if r["rc"] != 0:
        raise RuntimeError(f"snapshot failed: {(r['err'] or r['out'])[:200]}")
    return json.loads(r["out"].strip().splitlines()[-1])


def ask_model(model: str, prompt: str, timeout=150):
    """opencode CLI — MENSAGEM ANTES DE --file (yargs array pitfall)."""
    tmp = os.path.join(os.environ.get("TMPDIR", "."), f"ub2-{int(time.time()*1000)}.txt")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(prompt)
    try:
        p = subprocess.run([OC_BIN, "run", "--model", model,
                            "Follow the instructions in the attached prompt file exactly. Reply with ONLY the JSON object requested.",
                            "--file", tmp],
                           capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return ""
    finally:
        try: os.remove(tmp)
        except Exception: pass


def parse_action(reply: str):
    m = re.search(r"\{[^{}]*\"action\"[^{}]*\}", reply, re.S) or re.search(r"\{[\s\S]*?\}", reply)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


# ---------------- JEV / TypeSafe (tier 1) ----------------

TYPESAFE_URL = "https://api.typesafe.ai/v1/systemone"
JEV_OPS = {
    "click": "Activate a button, link, checkbox or toggle",
    "type": "Enter text into an empty or wrong input field",
    "select": "Choose an option from the select dropdown",
    "done": "The goal is already complete on this page",
    "blocked": "The goal cannot be achieved with these elements",
}


def _load_env_file():
    """Ler TYPESAFE_API_KEY do .env do Hermes se nao estiver no ambiente."""
    key = os.environ.get("TYPESAFE_API_KEY")
    if key:
        return key
    for p in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", ".env"),):
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    if line.startswith("TYPESAFE_API_KEY="):
                        return line.strip().split("=", 1)[1]
        except Exception:
            continue
    return None


def ask_jev(state_block: str, goal: str, els: list, text_helper=None, timeout=30):
    """Uma request JEV: operation + target heads especulativos (+ text via Noul-free helper).
    Retorna (act_dict, latency_s, usage)."""
    import urllib.request, urllib.error
    key = _load_env_file()
    if not key:
        raise RuntimeError("TYPESAFE_API_KEY ausente (env ou hermes/.env)")

    table_lines = [f"[{e['idx']}] {e['tag']}{'/' + e['role'] if e['role'] else ''} · {e['text']}"
                   for e in els if e.get("visible", True)]
    state = f"""Browser page goal: {goal}

{state_block}

Interactive elements (index · tag · state):
""" + "\n".join(table_lines)

    # targets especulativos: so elementos visiveis
    criteria_target = {}
    for e in els:
        if not e.get("visible", True):
            continue
        label = f"{e['tag']} {e.get('id') or e.get('name') or ''}: {e['text'][:60]}".strip()
        criteria_target[str(e["idx"])] = label

    questions = {
        "operation": {
            "type": "choice",
            "instructions": "Which browser operation best advances the goal?",
            "criteria": JEV_OPS,
        },
        "target": {
            "type": "choice",
            "instructions": "Which element index should the operation apply to? (Speculative: answer for click/type/select cases.)",
            "criteria": criteria_target,
        },
    }

    body = json.dumps({"state": state, "model": "jev-latest", "questions": questions}).encode()
    req = urllib.request.Request(TYPESAFE_URL, data=body, headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body_txt = e.read()[:200]
        raise RuntimeError(f"Jev request failed: {e} {body_txt.decode(errors='replace')}")
    except Exception as e:
        raise RuntimeError(f"Jev request failed: {e}")
    lat = round(time.time() - t0, 2)

    op = d["answers"]["operation"]
    tgt = d["answers"]["target"]
    act = {
        "action": op["choice"],
        "element": int(tgt["choice"]) if str(tgt.get("choice", "0")).isdigit() else 0,
        "value": "",
        "reason": f"jev conf op={op.get('confidence')} tgt={tgt.get('confidence')}",
        "_probabilities": {"op": op.get("probabilities"), "tgt": tgt.get("probabilities")},
        "_usage": d.get("usage", {}),
    }
    # value para type/select: pedir ao text-helper (LLM) OU fixo pelo goal —
    # JEV nao gera texto; para forms com valores no goal, extrair aqui.
    if act["action"] in ("type", "select") and text_helper:
        act["value"] = text_helper(act, els)
    return act, lat, d.get("usage", {})


EXEC_JS_TEMPLATE = """(() => {{
  const els = [];
  const walk = (root) => {{
    for (const n of root.querySelectorAll('*')) {{
      const tag = n.tagName.toLowerCase();
      if (['a','button','input','select','textarea'].includes(tag) || n.getAttribute('role') === 'button') els.push(n);
    }}
  }};
  walk(document);
  for (const host of document.querySelectorAll('*')) {{ if (host.shadowRoot) {{ try {{ walk(host.shadowRoot); }} catch(e){{}} }} }}
  const el = els[{idx} - 1];
  if (!el) return 'element not found';
  const a = {act};
  if (a.action === 'type') {{
    el.focus(); el.value = a.value || '';
    el.dispatchEvent(new Event('input', {{bubbles:true}}));
    el.dispatchEvent(new Event('change', {{bubbles:true}}));
    return 'typed ' + (a.value||'');
  }}
  if (a.action === 'select') {{
    const want = (a.value || '').toLowerCase().trim();
    let opt = Array.from(el.options).find(o => o.text.toLowerCase().trim() === want || o.value.toLowerCase().trim() === want);
    if (!opt) opt = Array.from(el.options).find(o => o.text.toLowerCase().includes(want));
    if (!opt) return 'option not found: ' + a.value;
    el.value = opt.value;
    el.dispatchEvent(new Event('change', {{bubbles:true}}));
    el.dispatchEvent(new Event('input', {{bubbles:true}}));
    return 'selected ' + opt.text + ' (value=' + opt.value + ')';
  }}
  el.click();
  return 'clicked ' + (el.innerText || el.getAttribute('aria-label') || '').slice(0, 40);
}})()"""


def execute(act: dict):
    idx = int(act.get("element") or 0)
    r = harness(f"print(js({json.dumps(EXEC_JS_TEMPLATE.format(idx=idx, act=json.dumps(act)))}))")
    return (r["out"] or r["err"]).strip()


def verify(spec: str):
    """Verifier independente por CÓDIGO (inline JS — sem confiar no modelo).
    Formatos: text_contains:X | url_contains:X | title_contains:X | field_value:sel|expected
    Pipe dentro do arg: usar '||' como separador duplo se necessário."""
    kind, _, rest = spec.partition(":")
    arg = rest
    if kind == "text_contains":
        expr = (f"(() => (document.body ? document.body.innerText : '').includes({json.dumps(arg)}) "
                f"? 'PASS: text contains' : 'FAIL: text missing')()")
    elif kind == "url_contains":
        expr = f"(() => (location.href.includes({json.dumps(arg)}) ? 'PASS: url' : 'FAIL: url=' + location.href))()"
    elif kind == "title_contains":
        expr = f"(() => (document.title.includes({json.dumps(arg)}) ? 'PASS: title' : 'FAIL: title=' + document.title))()"
    elif kind == "field_value":
        sel, _, expected = rest.partition("|")
        expr = (f"(() => {{ const el = document.querySelector({json.dumps(sel)}); if (!el) return 'FAIL: no element'; "
                f"const v = el.value !== undefined ? el.value : el.innerText; "
                f"return (v === {json.dumps(expected)} || v.includes({json.dumps(expected)})) ? 'PASS: field=' + v : 'FAIL: field=' + v; }})()")
    else:
        return "FAIL: unknown verifier"
    r = harness(f"print(js({json.dumps(expr)}))")
    out = (r["out"] or r["err"]).strip()
    return "PASS" if "PASS" in out else f"FAIL ({out[:80]})"


def human_pause(lo=0.3, hi=1.2):
    time.sleep(0.3 + (hi - lo) * 0.5)


def run(url, goal, model, max_steps, verify_spec, record, engine="opencode", text_helper=None):
    log = {"url": url, "goal": goal, "model": model, "steps": [], "result": None}
    rec_name = f"ub2-{int(time.time())}"
    pre = f'start_recording(name="{rec_name}", title="{goal[:40]}")\n' if record else ""
    harness(f'{pre}goto_url("{url}")\nimport time as _t\n_t.sleep(1.5)', timeout=90)

    last_act = None
    same_count = 0
    for step in range(max_steps):
        t0 = time.time()
        try:
            state = snapshot()
        except RuntimeError as e:
            log["steps"].append({"error": str(e)})
            break

        els = state.get("elements", [])
        table = "\n".join(
            f"[{e['idx']}] {e['tag']}{'/' + e['role'] if e['role'] else ''} · {e['text']}"
            for e in els if e.get("visible", True))[:3000]
        page_text = state.get("pageText", "")[:1500]

        prompt = None
        if engine == "typesafe":
            state_block = (f"Current page: {state.get('title','')} ({state.get('url','')})\n"
                           f"Page text: {page_text}")
            try:
                act, jlat, usage = ask_jev(state_block, goal, els, text_helper)
                log["steps"].append({"step": step, "parsed": act, "latency_s": jlat,
                                     "engine": "jev", "usage": usage})
                reply = ""  # ja parseado
            except RuntimeError as e:
                log["steps"].append({"step": step, "error": str(e), "engine": "jev"})
                break
        else:
            prompt = f"""You are a browser agent. GOAL: {goal}

Current page: {state.get('title','')} ({state.get('url','')})
Page text (first 1500 chars): {page_text}

Interactive elements (index · tag · state):
{table}

Reply with ONLY one JSON object, no markdown:
{{"action": "click|type|select|done|blocked", "element": <index>, "value": "<text if type/select>", "reason": "<short>"}}
Rules:
- If the goal mentions a label that does not exactly match an element, click the closest match instead of blocking.
- For 'select' elements use the option text.
- Fields already filled (value="...") do NOT need to be re-typed.
- If goal is complete, use "done" with the requested info in reason.
- If genuinely impossible, use "blocked"."""

        if engine == "opencode":
            reply = ask_model(model, prompt or "")
            act = parse_action(reply)
            log["steps"].append({"step": step, "parsed": act,
                                 "latency_s": round(time.time() - t0, 1),
                                 "reply": reply[:200]})
        if not act:
            continue

        key = (act.get("action"), act.get("element"))
        same_count = same_count + 1 if key == last_act else 0
        last_act = key
        if same_count >= 2:
            # VERIFIER NO ABORT: o modelo pode ter completado sem perceber (caso real T4 deepseek).
            if verify_spec:
                ok = verify(verify_spec)
                log["steps"].append({"loop_guard": f"same action x3: {key}",
                                     "verifier_on_abort": verify_spec, "verdict": ok})
                log["result"] = "DONE-VERIFIED" if ok == "PASS" else "LOOP-ABORT"
            else:
                log["steps"].append({"loop_guard": f"same action x3: {key} -> abort"})
                log["result"] = "LOOP-ABORT"
            break

        if act["action"] == "done":
            if verify_spec:
                ok = verify(verify_spec)
                log["steps"].append({"verifier": verify_spec, "verdict": ok})
                if ok == "PASS":
                    log["result"] = "DONE-VERIFIED"
                    break
                continue  # verifier falhou: mais ate 3 ciclos (max_steps cobre)
            log["result"] = "DONE"
            break
        if act["action"] == "blocked":
            log["result"] = "BLOCKED"
            break

        exec_result = execute(act)
        log["steps"][-1]["exec"] = exec_result
        human_pause()

    if record:
        harness("stop_recording()", timeout=60)
    return log


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--goal", required=True)
    ap.add_argument("--engine", choices=["typesafe", "opencode"], default=None,
                    help="typesafe = JEV tier 1 (default se TYPESAFE_API_KEY presente); opencode = free models tier 2")
    ap.add_argument("--model", default="opencode/mimo-v2.6-flash-free",
                    help="modelo do tier 2 (opencode)")
    ap.add_argument("--max-steps", type=int, default=10)
    ap.add_argument("--verify", default="")
    ap.add_argument("--record", action="store_true")
    args = ap.parse_args()

    engine = args.engine or ("typesafe" if _load_env_file() else "opencode")

    # text-helper para o JEV: valores de form vem do proprio goal (regex key=value),
    # texto livre seria gerado por LLM (nao necessario para a bateria atual).
    def goal_text_helper(act, els):
        m = re.search(r"name=([^,]+),\s*email=([^\s,]+)", args.goal)
        el = els[int(act.get("element") or 1) - 1] if act.get("element") else {}
        if m:
            if el.get("id") == "name" or "name" in (el.get("text") or ""):
                return m.group(1)
            if el.get("id") == "email":
                return m.group(2)
        if el.get("tag") == "select":
            ms = re.search(r"plan=(\w+)", args.goal)
            if ms:
                return ms.group(1)
        return ""

    result = run(args.url, args.goal, args.model, args.max_steps, args.verify,
                 args.record, engine=engine,
                 text_helper=goal_text_helper if engine == "typesafe" else None)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    sys.exit(0 if "DONE" in str(result.get("result")) else 1)
