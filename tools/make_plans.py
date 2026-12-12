"""Alternatif sinyal planları (B ve C) üretir.

Fikir: Plan A = ağdaki mevcut (baseline) plan. Plan B, 1. yeşil fazı uzatır; Plan C, 2. yeşil fazı uzatır.
Toplam çevrim süresi A ile AYNI kalır (diğer yeşiller kısalır). Sarı/kırmızı fazlara dokunulmaz.

Kullanım:
    python tools/make_plans.py --net sumo/data/net.net.xml --tls J1 J2 J3 --delta 12 --out sumo/tls/plans.add.xml
"""
import argparse
import sumolib

MIN_GREEN = 6  # bir yeşil faz bundan kısa olmasın


def is_green(state):
    s = state.lower()
    return ("g" in s) and ("y" not in s)


def make_variant(phases, boost_ord, delta):
    greens = [i for i, p in enumerate(phases) if is_green(p.state)]
    if len(greens) < 2 or boost_ord >= len(greens):
        return None
    durs = [p.duration for p in phases]
    others = [g for g in greens if g != greens[boost_ord]]
    # en fazla ne kadar alabiliriz?
    room = sum(max(0, durs[g] - MIN_GREEN) for g in others)
    d = min(delta, room)
    if d <= 0:
        return None
    durs[greens[boost_ord]] += d
    left = d
    # eşit paylaşarak azalt
    while left > 1e-9:
        cand = [g for g in others if durs[g] - MIN_GREEN > 1e-9]
        if not cand:
            break
        share = left / len(cand)
        for g in cand:
            take = min(share, durs[g] - MIN_GREEN)
            durs[g] -= take
            left -= take
    return [(round(x), p.state) for x, p in zip(durs, phases)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--net", required=True)
    ap.add_argument("--tls", nargs="+", required=True)
    ap.add_argument("--delta", type=float, default=12.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    net = sumolib.net.readNet(a.net, withPrograms=True)
    lines = ['<additional>']
    for tid in a.tls:
        tls = net.getTLS(tid)
        prog = list(tls.getPrograms().values())[0]
        phases = prog.getPhases()
        base_cycle = sum(p.duration for p in phases)
        for name, boost in (("B", 0), ("C", 1)):
            v = make_variant(phases, boost, a.delta)
            if v is None:
                print(f"UYARI: {tid} için plan {name} üretilemedi (yeşil faz sayısı < 2 ya da yeşiller çok kısa)")
                continue
            # SUMO çevrim süresini tamsayıya yuvarlarken 1 sn kayabilir; farkı son yeşil fazdan düzelt
            diff = base_cycle - sum(d for d, _ in v)
            if diff:
                gi = [i for i, (d, s) in enumerate(v) if is_green(s)][-1]
                v[gi] = (v[gi][0] + int(diff), v[gi][1])
            lines.append(f'    <tlLogic id="{tid}" type="static" programID="{name}" offset="0">')
            for d, s in v:
                lines.append(f'        <phase duration="{d}" state="{s}"/>')
            lines.append('    </tlLogic>')
            print(f"{tid} plan {name}: {[d for d, _ in v]}  (A: {[p.duration for p in phases]})")
    lines.append('</additional>')
    open(a.out, "w").write("\n".join(lines) + "\n")
    print("yazıldı:", a.out)


if __name__ == "__main__":
    main()
