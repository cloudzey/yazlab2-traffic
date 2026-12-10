import yaml
from decision.logic import JunctionState, decide, next_level
cfg = yaml.safe_load(open("config/thresholds.yaml", encoding="utf-8"))

def w(end, q, wt, p0=0, p1=0):
    return {"window_end": end, "avg_queue": q, "avg_waiting": wt, "avg_queue_p0": p0, "avg_queue_p1": p1}

def test_hysteresis():
    assert next_level("low", 11, 0, cfg) == "high"
    assert next_level("high", 8, 15, cfg) == "high"      # çıkış eşiğinin üstünde: high kalır
    assert next_level("high", 5, 10, cfg) == "medium"
    assert next_level("medium", 2, 5, cfg) == "low"

def test_needs_n_windows_and_interval():
    st = JunctionState()
    assert decide(st, w(10, 12, 25, 9, 3), cfg) is None   # 1. pencere
    assert decide(st, w(20, 12, 25, 9, 3), cfg) is None   # 2.
    assert decide(st, w(30, 12, 25, 9, 3), cfg) == "B"    # 3. -> B (p0 büyük)
    assert decide(st, w(40, 12, 25, 3, 9), cfg) is None   # min aralık dolmadı
    assert st.plan == "B"

def test_back_to_A():
    st = JunctionState(); st.plan = "B"; st.last_change = 30
    assert decide(st, w(100, 1, 2), cfg) == "A"

def test_c_when_p1_bigger():
    st = JunctionState()
    for t in (10, 20): decide(st, w(t, 12, 25, 2, 9), cfg)
    assert decide(st, w(30, 12, 25, 2, 9), cfg) == "C"