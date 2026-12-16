#!/usr/bin/env python3
"""Generate ProVerif P1 models for a model with k files (scalability study).

Usage: gen_p1_nfiles.py K MODE OUTFILE
  MODE in {strict, ignore_unsigned, fixed}
"""
import sys

def gen(k: int, mode: str) -> str:
    names = [f"n{i}" for i in range(1, k + 1)]
    ws = [f"w{i}" for i in range(1, k + 1)]
    cs = [f"c{i}" for i in range(1, k + 1)]
    ms = [f"m{i}" for i in range(1, k + 1)]
    ds = [f"d{i}" for i in range(1, k + 1)]
    extra = mode in ("ignore_unsigned", "fixed")
    L = []
    L.append(f"(* auto-generated: OMS P1, {k} files, mode={mode} *)")
    L += ["free c: channel.", "type skey.", "type pkey.", "fun pk(skey): pkey.",
          "fun sign(bitstring, skey): bitstring.",
          "reduc forall m: bitstring, k: skey; checksign(sign(m, k), pk(k)) = m.",
          "fun h(bitstring): bitstring.",
          f"free {', '.join(names)}: bitstring.",
          "event Signed(bitstring, bitstring).", "event Load(bitstring, bitstring).",
          "event Accept.",
          "query n: bitstring, x: bitstring; event(Load(n, x)) ==> event(Signed(n, x)).",
          "query event(Accept).", ""]
    manifest = "(" + ", ".join(f"({n}, h({w}))" for n, w in zip(names, ws)) + ")"
    L.append("let Publisher(sk: skey) =")
    L.append("  " + " ".join(f"new {w}: bitstring;" for w in ws))
    L.append("  " + " ".join(f"event Signed({n}, {w});" for n, w in zip(names, ws)))
    L.append(f"  let manifest = {manifest} in")
    L.append(f"  out(c, (sign(manifest, sk), {', '.join(ws)})).")
    L.append("")
    inp = ", ".join(f"{x}: bitstring" for x in cs)
    if extra:
        inp += ", fx: bitstring, cx: bitstring"
    L.append("let Verifier(pkP: pkey) =")
    L.append(f"  in(c, (s: bitstring, {inp}));")
    pat = "(" + ", ".join(f"({m}: bitstring, {d}: bitstring)" for m, d in zip(ms, ds)) + ")"
    L.append(f"  let {pat} = checksign(s, pkP) in")
    L.append("  if " + " && ".join(f"{m} = {n} && h({cc}) = {d}" for m, n, cc, d in zip(ms, names, cs, ds)) + " then")
    if extra:
        L.append("  if " + " && ".join(f"fx <> {n}" for n in names) + " then")
    loads = " ".join(f"event Load({n}, {cc});" for n, cc in zip(names, cs))
    if mode == "ignore_unsigned":
        loads += " event Load(fx, cx);"
    L.append(f"  {loads} event Accept.")
    L.append("")
    L.append("process new sk: skey; out(c, pk(sk)); ((!Publisher(sk)) | (!Verifier(pk(sk))))")
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    k, mode, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    open(out, "w").write(gen(k, mode))
