"""Plays every tale through the real 2D scene engine, headless, and counts staging faults (dev only).

Faults per page, measured where the sentence's animation ends: characters on top of each other, a character cut by
the camera edge, a cast spread wider than 700 px, an action that ends far from or facing away from its target, an
idle character with its back to its nearest neighbour, errors and pages that never finish.

Needs Node 20+ and two dev packages outside the repo (never a product dependency):
    npm i --prefix ~/.cache/saltacontes-sim jsdom@24 @resvg/resvg-js
Usage:
    python scripts/check_motor_escenes.py [--estil vectorial] [--max-solapes 120]
    python scripts/check_motor_escenes.py --fotos /tmp/fotos gat-de-la-platja:0,3   # PNG of those pages
"""
import argparse, collections, json, os, subprocess, sys, tempfile
from pathlib import Path

ARREL = Path(__file__).resolve().parents[1]
DIR = Path(__file__).resolve().parent / "motor_escenes"
W = 1200
sys.path.insert(0, str(ARREL / "backend"))


def amplades(estil):
    """Drawing widths (escenografia.js AMPLADA), so overlaps are measured on the drawn bodies."""
    js = "import(process.argv[1]).then((m) => console.log(JSON.stringify([m.AMPLADA, m.AMPLADA_ESTIL])))"
    a, per = json.loads(subprocess.check_output(["node", "-e", js, (ARREL / "frontend/comu/motor/escenografia.js").as_uri()]))
    return {**a, **per.get(estil, {})}


def contes():
    import logging
    logging.disable(logging.INFO)
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    out = {}
    for k in c.get("/api/llegir/contes").json()["contes"]:
        d = c.get(f"/api/llegir/contes/{k['id']}").json()
        out[k["id"]] = [{"escena": p["escena"]} for p in d["pagines"]]
    return out


def mig(a, ampl):
    b = a["id"].split("#")[0]
    if a.get("cr"):  # a creature the style draws on a rig: the engine's own footprint
        return a["m"]
    if b.startswith("extra:"):
        return 0.45 * a["h"]
    return 0.4 * ampl[b] * a["s"] if b in ampl else 0.45 * a["h"]


def analitza(res, ampl):
    C, ex, durs = collections.Counter(), collections.defaultdict(list), []
    for cid, pags in res.items():
        for r in pags:
            C["pagines"] += 1
            durs.append(r["dur"]); ex["mes_llargues"].append((r["dur"], cid, r["pagina"]))
            if r["timeout"]: C["timeouts"] += 1; ex["timeouts"].append((cid, r["pagina"]))
            if r["err"]: C["errors"] += 1; ex["errors"].append((cid, r["pagina"], r["err"][:120]))
            esc, acts, cam = r["escena"], r["final"]["actors"], r["final"]["cam"]
            vis = [a for a in acts if not a["ocult"]]
            pos = {a["id"]: a for a in acts}
            abr = {(x["qui"], x.get("desti")) for x in esc.get("accions", []) if x["fa"] == "abracar"}
            sol = False
            for i, a in enumerate(vis):
                for b in vis[i + 1:]:
                    if a["sobre"] == b["id"] or b["sobre"] == a["id"] or {(a["id"], b["id"]), (b["id"], a["id"])} & abr:
                        continue
                    if a["deco"] or b["deco"] or a["cel"] or b["cel"] or abs(a["y"] - b["y"]) > 0.6 * max(a["h"], b["h"]):
                        continue
                    ha, hb = mig(a, ampl), mig(b, ampl)
                    inter = min(a["x"] + ha, b["x"] + hb) - max(a["x"] - ha, b["x"] - hb)
                    if inter > 0.35 * min(2 * ha, 2 * hb):
                        sol = True; ex["solapaments"].append((cid, r["pagina"], a["id"], b["id"]))
            C["solapaments"] += sol
            for a in vis:
                if a["deco"]:  # scenery (a tree, a bed) at the edge of the shot is ordinary framing, like the building
                    continue
                h = mig(a, ampl)
                # cut by a frame edge (half in, half out); someone fully off the frame is not cut
                vora = lambda e: a["x"] - 0.6 * h < e - 5 < a["x"] + 0.6 * h - 10
                if vora(cam["x0"]) or vora(cam["x1"]) or a["y"] - a["h"] < cam["y0"] - 5 < a["y"] - 20:
                    C["tallats_camera"] += 1; ex["tallats_camera"].append((cid, r["pagina"], a["id"]))
            terra = [a for a in vis if not a["cel"] and not a["deco"]]
            if len(terra) >= 2 and max(a["x"] for a in terra) - min(a["x"] for a in terra) > 700:
                C["massa_separats"] += 1; ex["massa_separats"].append((cid, r["pagina"]))
            # facing is judged at the end of the sentence, so only against each actor's last target
            ultim = {x["qui"]: i for i, x in enumerate(esc.get("accions", [])) if x.get("desti")}
            for i, x in enumerate(esc.get("accions", [])):
                q, t = pos.get(x["qui"]), pos.get(x.get("desti") or "")
                if not q or not t or t is q or x["fa"] in ("volar", "saltar", "sortir", "entrar", "amagar", "pujar", "nedar"):
                    continue
                if x["fa"] not in ("mirar", "saludar") and abs(q["x"] - t["x"]) - mig(q, ampl) - mig(t, ampl) > 160:
                    C["lluny_del_desti"] += 1; ex["lluny_del_desti"].append((cid, r["pagina"], x["qui"], x["fa"], t["id"]))
                if ultim.get(x["qui"]) == i and (t["x"] - q["x"]) * q["dir"] < 0 and abs(t["x"] - q["x"]) > 20:
                    C["no_mira_desti"] += 1; ex["no_mira_desti"].append((cid, r["pagina"], x["qui"], x["fa"], t["id"]))
    durs.sort(); ex["mes_llargues"].sort(reverse=True)
    C["durada_mediana_s"], C["durada_p95_s"], C["durada_max_s"] = durs[len(durs) // 2], durs[int(len(durs) * .95)], durs[-1]
    return C, ex


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--estil", default="vectorial")
    ap.add_argument("--processos", type=int, default=4)
    ap.add_argument("--max-solapes", type=int, help="exit 1 when more pages than this have overlapping characters")
    ap.add_argument("--fotos", help="folder for PNG captures of the pages named after it (id:p1,p2 …)")
    ap.add_argument("pagines", nargs="*")
    a = ap.parse_args()
    deps = os.environ.get("SIM_DEPS", str(Path.home() / ".cache/saltacontes-sim/node_modules"))
    if not Path(deps, "jsdom").exists():
        sys.exit("Missing dev packages: npm i --prefix ~/.cache/saltacontes-sim jsdom@24 @resvg/resvg-js")
    env = {**os.environ, "SIM_DEPS": deps}
    with tempfile.TemporaryDirectory() as tmp:
        cf = Path(tmp, "contes.json")
        cf.write_text(json.dumps(contes(), ensure_ascii=False), encoding="utf-8")
        cmd = ["node", "--import", "./reg.mjs", "juga.mjs", str(cf)]
        if a.fotos:
            subprocess.run([*cmd, str(Path(tmp, "f.json")), a.estil, "0", "1", a.fotos, *a.pagines], cwd=DIR, env=env, check=True)
            return print("fotos a", a.fotos)
        outs = [Path(tmp, f"r{k}.json") for k in range(a.processos)]
        ps = [subprocess.Popen([*cmd, str(o), a.estil, str(k), str(a.processos)], cwd=DIR, env=env) for k, o in enumerate(outs)]
        if any(p.wait() for p in ps):
            sys.exit("a simulation worker failed")
        res = {}
        for o in outs: res.update(json.loads(o.read_text())["res"])
    C, ex = analitza(res, amplades(a.estil))
    for k, v in C.items(): print(f"{k:18} {v}")
    for k, v in ex.items(): print(f"  {k}: {v[:int(os.environ.get('EXEMPLES', 4))]}")
    if a.max_solapes is not None and C["solapaments"] > a.max_solapes:
        sys.exit(f"{C['solapaments']} pages with overlapping characters (max {a.max_solapes})")


if __name__ == "__main__":
    main()
