"""
バイト列から、赤外線リモコンのパルスの長さ（µs）を作る。ir_decode.py の逆。

Pico 2W（MicroPython）でも PC（CPython）でも動く。ハードウェアには触らない。

出力 durations: [マーク, スペース, マーク, ..., マーク]（µs・最後は必ずマークで終わる）
"""

import ir_decode as d

# 家製協（AEHA）の基準時間 T。規格は 350〜500µs。受信した値（例: 437）を渡してもよい
AEHA_DEFAULT_T = 425


def _space_bits(bytes_, mark, zero_space, one_space):
    """1バイトずつ下位ビットから、マーク＋スペースの組にする"""
    out = []
    for b in bytes_:
        for i in range(d.BITS_PER_BYTE):
            out.append(mark)
            out.append(one_space if (b >> i) & 1 else zero_space)
    return out


def encode_nec(bytes_):
    """NEC 形式。bytes_ は4バイト（標準はアドレス・反転・コマンド・反転。独自データもそのまま送れる）"""
    if len(bytes_) != d.NEC_BITS // d.BITS_PER_BYTE:
        raise ValueError("NEC は4バイトです: {}バイト".format(len(bytes_)))
    out = [d.NEC_LEADER_MARK, d.NEC_LEADER_SPACE]
    out += _space_bits(bytes_, d.NEC_BIT_MARK, d.NEC_ZERO_SPACE, d.NEC_ONE_SPACE)
    out.append(d.NEC_BIT_MARK)          # 終わりのマーク
    return out


def encode_nec_standard(address, command):
    """NEC 形式の標準（アドレス・反転・コマンド・反転）"""
    return encode_nec([address, address ^ 0xFF, command, command ^ 0xFF])


def encode_aeha(bytes_, t=AEHA_DEFAULT_T):
    """家製協（AEHA）形式。bytes_ は何バイトでもよい（カスタマーコードから最後のバイトまで）"""
    if len(bytes_) == 0:
        raise ValueError("AEHA は1バイト以上です")
    t = round(t)
    out = [d.AEHA_LEADER_MARK_T * t, d.AEHA_LEADER_SPACE_T * t]
    out += _space_bits(bytes_, t, t, d.AEHA_ONE_SPACE_T * t)
    out.append(t)                       # 終わりのマーク
    return out


def aeha_checksum(data):
    """Panasonic のテレビで見つけた決まり: 最後のバイト = 3バイト目から最後の1つ前までの XOR"""
    value = 0
    for b in data[2:]:
        value ^= b
    return value
