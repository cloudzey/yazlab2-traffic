"""Karar mantığı (Kafka'dan bağımsız, saf Python: kolay test edilir).
Seviye: low / medium / high.  Plan: A (baseline), B (1. yeşil faz uzun), C (2. yeşil faz uzun)."""


class JunctionState:
    def __init__(self):
        self.level = "low"
        self.high_count = 0
        self.plan = "A"
        self.last_change = -10**9   # sim-sn (pencere bitiş zamanı)


def next_level(prev, avg_queue, avg_waiting, cfg):
    """Hysteresis: high'a girmek için 'enter' eşiği, çıkmak için daha düşük 'exit' eşiği gerekir."""
    he, hx, lo = cfg["high_enter"], cfg["high_exit"], cfg["low"]
    if prev == "high":
        if avg_queue <= hx["avg_queue"] and avg_waiting <= hx["avg_waiting"]:
            prev = "medium"          # high'dan çıktı; aşağıda low mu medium mu bakılır
        else:
            return "high"
    elif avg_queue >= he["avg_queue"] or avg_waiting >= he["avg_waiting"]:
        return "high"
    if avg_queue <= lo["avg_queue"] and avg_waiting <= lo["avg_waiting"]:
        return "low"
    return "medium"


def decide(state, m, cfg):
    """m: traffic.metrics mesajı (dict). Plan değişimi gerekiyorsa hedef planı ('A'/'B'/'C') döner, yoksa None."""
    new_level = next_level(state.level, m["avg_queue"], m["avg_waiting"], cfg)
    if new_level != state.level:
        # seviye geçişini logla: hysteresis (giriş/çıkış eşikleri) loglarda izlenebilsin
        print(f"[decision] {m.get('junction_id', '?')}: seviye {state.level} -> {new_level} "
              f"(t={m.get('window_end')}, q={m['avg_queue']:.1f}, w={m['avg_waiting']:.1f})", flush=True)
    state.level = new_level
    state.high_count = state.high_count + 1 if state.level == "high" else 0
    t = m["window_end"]
    waited_enough = (t - state.last_change) >= cfg["min_control_interval"]

    target = None
    if state.level == "high" and state.high_count >= cfg["consecutive_windows"] and waited_enough:
        # hangi yeşil fazın şeritlerinde kuyruk daha büyük -> o faza uzun yeşil veren plan
        p0, p1 = m.get("avg_queue_p0", 0), m.get("avg_queue_p1", 0)
        k = 1 + cfg.get("switch_margin", 0.0)   # ping-pong freni: B<->C için diğer taraf belirgin büyük olmalı
        if state.plan == "B":
            target = "C" if p1 > p0 * k else "B"
        elif state.plan == "C":
            target = "B" if p0 > p1 * k else "C"
        else:
            target = "B" if p0 >= p1 else "C"
        if cfg.get("bc_via_a", False) and {state.plan, target} == {"B", "C"}:
            target = "A"   # B<->C doğrudan geçiş yok: önce A'ya dön, kuyruk dengelensin
    elif state.level == "low" and state.plan != "A" and waited_enough:
        target = "A"

    if target and target != state.plan:
        state.plan = target
        state.last_change = t
        state.high_count = 0
        return target
    return None