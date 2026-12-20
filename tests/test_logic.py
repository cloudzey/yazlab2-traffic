import yaml
from decision.logic import JunctionState, decide, next_level
cfg = {"high_enter": {"avg_queue": 10, "avg_waiting": 20}, "high_exit": {"avg_queue": 6, "avg_waiting": 12}, "low": {"avg_queue": 3, "avg_waiting": 8}, "consecutive_windows": 3, "min_control_interval": 60}  # sabit test eşikleri: ayar yapılınca testler bozulmasın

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


def test_margin_blocks_pingpong():
    c = dict(cfg, switch_margin=0.2)
    st = JunctionState(); st.plan = "B"
    for t in (10, 20): decide(st, w(t, 12, 25, 10, 11), c)
    assert decide(st, w(30, 12, 25, 10, 11), c) is None   # p1 sadece %10 büyük -> B'de kal
    assert decide(st, w(40, 12, 25, 10, 13), c) == "C"    # %30 büyük -> C'ye geç


def test_bc_via_a():
    c = dict(cfg, bc_via_a=True)
    st = JunctionState(); st.plan = "B"
    for t in (10, 20): decide(st, w(t, 12, 25, 2, 9), c)
    assert decide(st, w(30, 12, 25, 2, 9), c) == "A"    # B'den C'ye doğrudan değil, önce A
    st2 = JunctionState(); st2.plan = "B"
    for t in (10, 20): decide(st2, w(t, 12, 25, 2, 9), cfg)
    assert decide(st2, w(30, 12, 25, 2, 9), cfg) == "C"  # bayrak kapalıyken eski davranış