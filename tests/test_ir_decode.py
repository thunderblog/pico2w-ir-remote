"""PC で python -m pytest test_ir_decode.py（または python test_ir_decode.py）"""
import random
import ir_decode as d


def jitter(values, rate=0.08, seed=1):
    rnd = random.Random(seed)
    return [round(v * (1 + rnd.uniform(-rate, rate))) for v in values]


def nec_frame(address, command):
    bytes_ = [address, address ^ 0xFF, command, command ^ 0xFF]
    out = [9000, 4500]
    for b in bytes_:
        for i in range(8):
            out += [560, 1690 if (b >> i) & 1 else 560]
    out += [560]
    return out


def aeha_frame(data, t=425):
    out = [8 * t, 4 * t]
    for b in data:
        for i in range(8):
            out += [t, 3 * t if (b >> i) & 1 else t]
    out += [t]
    return out


def sony_frame(command, address, bits=12):
    value = command | (address << 7)
    out = [2400, 600]
    for i in range(bits):
        out += [1200 if (value >> i) & 1 else 600, 600]
    return out[:-1]


def test_nec():
    r = d.decode(jitter(nec_frame(0x04, 0x08)))
    assert r["format"] == "NEC" and r["address"] == 0x04 and r["command"] == 0x08 and r["command_ok"]


def test_nec_repeat():
    assert d.decode([9000, 2250, 560]) == {"format": "NEC", "repeat": True}


def test_aeha():
    data = [0x02, 0x20, 0xE0, 0x04, 0x00, 0x48]
    r = d.decode(jitter(aeha_frame(data, t=430)))
    assert r["format"] == "AEHA" and r["bytes"] == data and r["customer"] == 0x2002 and r["bit_count"] == 48


def test_sony():
    r = d.decode(jitter(sony_frame(0x15, 0x01)))
    assert r["format"] == "SONY" and r["command"] == 0x15 and r["address"] == 0x01 and r["bit_count"] == 12


def test_unknown():
    assert d.decode([100, 100, 100])["format"] == "unknown"


def test_describe():
    assert "NEC" in d.describe(d.decode(nec_frame(1, 2)))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all ok")
