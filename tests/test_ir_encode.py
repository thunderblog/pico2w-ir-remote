"""PC で python test_ir_encode.py（ir_decode.py と同じフォルダで）"""
import ir_decode as d
import ir_encode as e


def test_nec_roundtrip():
    r = d.decode(e.encode_nec([0x85, 0xE3, 0x3A, 0x17]))
    assert r["format"] == "NEC" and r["bytes"] == [0x85, 0xE3, 0x3A, 0x17]


def test_nec_standard():
    r = d.decode(e.encode_nec_standard(0x04, 0x08))
    assert r["address"] == 0x04 and r["command"] == 0x08 and r["command_ok"]


def test_aeha_roundtrip_panasonic():
    data = [0x02, 0x20, 0x80, 0x00, 0x3D, 0xBD]
    durs = e.encode_aeha(data, t=437)
    assert len(durs) == 99                      # 受信したときと同じ 99 個
    r = d.decode(durs)
    assert r["format"] == "AEHA" and r["bytes"] == data and r["t_us"] == 437


def test_odd_length():
    assert len(e.encode_nec([1, 2, 3, 4])) % 2 == 1
    assert len(e.encode_aeha([1])) % 2 == 1


def test_checksum():
    assert e.aeha_checksum([0x02, 0x20, 0x80, 0x00, 0x3D]) == 0xBD
    assert e.aeha_checksum([0x02, 0x20, 0x80, 0x00, 0x20]) == 0xA0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all ok")
