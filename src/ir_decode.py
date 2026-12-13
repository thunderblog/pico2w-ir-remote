"""
赤外線リモコンのパルスの長さ（µs）から、方式を見分けてデータを取り出す。

Pico 2W（MicroPython）でも PC（CPython）でも動く。ハードウェアには触らない。

入力 durations: [マーク, スペース, マーク, スペース, ...]（µs）
  マーク   = 赤外線が出ている時間（受信機の出力が Low の時間）
  スペース = 赤外線が出ていない時間（受信機の出力が High の時間）

見分ける方式（数値は一般に知られている規格の値。実機の値は少しずれるので幅を持たせて比べる）
  NEC        : リーダー 9000/4500、ビットはマーク 560・スペース 560(0)/1690(1)、32ビット、下位ビットから
  NEC リピート: 9000/2250 のあと終わりのマーク
  家製協(AEHA): 基準時間 T=約425(350〜500)、リーダー 8T/4T、ビットはマーク T・スペース T(0)/3T(1)、下位ビットから
  SONY       : リーダー 2400 のマーク、スペース 600、ビットはマーク 600(0)/1200(1)、12・15・20ビット、下位ビットから
"""

# ── 許容する誤差 ─────────────────────────────────────
TOLERANCE = 0.25            # ±25%

# ── NEC ─────────────────────────────────────────────
NEC_LEADER_MARK = 9000
NEC_LEADER_SPACE = 4500
NEC_REPEAT_SPACE = 2250
NEC_BIT_MARK = 560
NEC_ZERO_SPACE = 560
NEC_ONE_SPACE = 1690
NEC_BITS = 32

# ── 家製協（AEHA） ───────────────────────────────────
AEHA_T_MIN = 350
AEHA_T_MAX = 500
AEHA_LEADER_MARK_T = 8
AEHA_LEADER_SPACE_T = 4
AEHA_ONE_SPACE_T = 3

# ── SONY ────────────────────────────────────────────
SONY_LEADER_MARK = 2400
SONY_SPACE = 600
SONY_ZERO_MARK = 600
SONY_ONE_MARK = 1200
SONY_BIT_COUNTS = (12, 15, 20)

BITS_PER_BYTE = 8


def near(value, target, tolerance=TOLERANCE):
    """value が target の ±tolerance の範囲に入っているか"""
    return abs(value - target) <= target * tolerance


def bits_to_bytes(bits):
    """下位ビットから届いたビット列を、バイトの一覧にする（端数のビットは捨てる）"""
    out = []
    for i in range(0, len(bits) - len(bits) % BITS_PER_BYTE, BITS_PER_BYTE):
        value = 0
        for j in range(BITS_PER_BYTE):
            value |= bits[i + j] << j
        out.append(value)
    return out


def bits_to_int(bits):
    """下位ビットから届いたビット列を、1つの整数にする"""
    value = 0
    for i, b in enumerate(bits):
        value |= b << i
    return value


def read_space_bits(durations, start, mark, zero_space, one_space):
    """マーク＋スペースで1ビットを表す方式（NEC・AEHA）のビットを読む"""
    bits = []
    i = start
    while i + 1 < len(durations):
        m, s = durations[i], durations[i + 1]
        if not near(m, mark):
            break
        if near(s, zero_space):
            bits.append(0)
        elif near(s, one_space):
            bits.append(1)
        else:
            break
        i += 2
    return bits


def decode_nec(durations):
    if len(durations) < 2 or not near(durations[0], NEC_LEADER_MARK):
        return None
    if near(durations[1], NEC_REPEAT_SPACE):
        return {"format": "NEC", "repeat": True}
    if not near(durations[1], NEC_LEADER_SPACE):
        return None
    bits = read_space_bits(durations, 2, NEC_BIT_MARK, NEC_ZERO_SPACE, NEC_ONE_SPACE)
    if len(bits) < NEC_BITS:
        return {"format": "NEC", "error": "ビットが足りません（{}ビット）".format(len(bits))}
    address, address_inv, command, command_inv = bits_to_bytes(bits[:NEC_BITS])
    result = {
        "format": "NEC",
        "repeat": False,
        "address": address,
        "command": command,
        "bytes": [address, address_inv, command, command_inv],
        # コマンドは反転と組で送る決まり。アドレスは拡張（16ビット）の機器もある
        "command_ok": (command ^ command_inv) == 0xFF,
        "extended_address": (address ^ address_inv) != 0xFF,
    }
    return result


def decode_aeha(durations):
    if len(durations) < 2:
        return None
    t = durations[0] / AEHA_LEADER_MARK_T
    if not (AEHA_T_MIN <= t <= AEHA_T_MAX):
        return None
    if not near(durations[1], AEHA_LEADER_SPACE_T * t):
        return None
    bits = read_space_bits(durations, 2, t, t, AEHA_ONE_SPACE_T * t)
    if len(bits) < BITS_PER_BYTE:
        return None
    data = bits_to_bytes(bits)
    return {
        "format": "AEHA",
        "t_us": round(t),
        "bit_count": len(bits),
        "bytes": data,
        # 最初の2バイトはカスタマーコード（メーカーを表す）
        "customer": (data[0] | (data[1] << BITS_PER_BYTE)) if len(data) >= 2 else None,
    }


def decode_sony(durations):
    if len(durations) < 2 or not near(durations[0], SONY_LEADER_MARK):
        return None
    if not near(durations[1], SONY_SPACE):
        return None
    bits = []
    i = 2
    while i < len(durations):
        m = durations[i]
        if near(m, SONY_ZERO_MARK):
            bits.append(0)
        elif near(m, SONY_ONE_MARK):
            bits.append(1)
        else:
            break
        # 最後のビットのあとにはスペースがない（または長い休み）
        if i + 1 < len(durations) and not near(durations[i + 1], SONY_SPACE):
            i += 2
            break
        i += 2
    if len(bits) not in SONY_BIT_COUNTS:
        return {"format": "SONY", "error": "ビット数が規格と違います（{}ビット）".format(len(bits))}
    command_bits = 7
    return {
        "format": "SONY",
        "bit_count": len(bits),
        "command": bits_to_int(bits[:command_bits]),
        "address": bits_to_int(bits[command_bits:]),
    }


def decode(durations):
    """方式を順に試し、最初に当てはまったものを返す。どれでもなければ unknown"""
    for decoder in (decode_nec, decode_sony, decode_aeha):
        result = decoder(durations)
        if result is not None:
            return result
    return {"format": "unknown", "count": len(durations)}


def describe(result):
    """結果を1〜2行の文字列にする（シェルと OLED 用）"""
    f = result["format"]
    if "error" in result:
        return "{}: {}".format(f, result["error"])
    if f == "NEC":
        if result.get("repeat"):
            return "NEC リピート（押しっぱなし）"
        data = " ".join("{:02X}".format(b) for b in result["bytes"])
        if result["command_ok"]:
            return "NEC addr=0x{:02X} cmd=0x{:02X} [{}]".format(result["address"], result["command"], data)
        # 時間の決まりは NEC だが、データが「コマンドとその反転」の形になっていない機器もある
        return "NEC形式 32bit [{}]（反転の組ではない独自データ）".format(data)
    if f == "AEHA":
        return "AEHA T={}us {}bit data={}".format(
            result["t_us"], result["bit_count"], " ".join("{:02X}".format(b) for b in result["bytes"]))
    if f == "SONY":
        return "SONY {}bit addr=0x{:X} cmd=0x{:02X}".format(
            result["bit_count"], result["address"], result["command"])
    return "不明な方式（パルス {} 個）".format(result.get("count", 0))
