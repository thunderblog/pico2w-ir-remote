"""
受信して記録した赤外線リモコンの信号を、Grove の IR LED から送り返す - Pico 2W（MicroPython）

配線（Grove Shield for Pi Pico）
  - Grove 赤外線エミッタ（IR LED）v1.2 : D20 ポート（GP20）。受信機（D18）とは別のポートに挿す

事前準備
  - ir_decode.py・ir_encode.py を Pico 本体に保存しておく

しくみ
  - 搬送波（38kHz・デューティ1/3）は PWM で作る
  - durations のマークのあいだだけ PWM を出し、スペースのあいだは止める
  - 時刻は「送り始めからの締め切り」で待つので、待ちのずれが積み重ならない

使い方
  実行すると番号の一覧が出るので、送りたい信号の番号を入れて Enter。
  エミッタは光の広がりが ±17° と狭いので、家電の受光部へまっすぐ向ける。
"""

import gc
import time

import machine
from machine import PWM, Pin

import ir_encode

# ── 設定 ─────────────────────────────────────────────
IR_TX_PIN = 20              # エミッタを挿した Grove ポートの GP 番号
CARRIER_HZ = 38_000         # 搬送波の周波数
DUTY_RATIO = 1 / 3          # 搬送波の点灯の割合（リモコンでよく使われる 1/3）
DUTY_MAX = 65535
REPEAT_GAP_MS = 40          # 同じ信号を続けて送るときのあいだ

# ── 送る信号（受信した durations をそのまま貼る）──────────
# MicroPython の dict は書いた順に並ぶとは限らないので、(名前, durations) のリストにして順番を固定する
SIGNALS = [
    ("I-O DATA レコーダー（受信した生データ）", [
        9028, 4482, 592, 1694, 562, 539, 592, 1690, 569, 565, 565, 536, 648, 483, 643, 515, 615, 1646,
        563, 1691, 565, 1668, 592, 565, 563, 540, 646, 483, 651, 1609, 590, 1666, 591, 1671, 587, 566,
        563, 1667, 592, 566, 563, 1668, 590, 1670, 588, 1666, 591, 565, 564, 569, 619, 1611, 592, 1663,
        592, 1668, 590, 564, 565, 1666, 594, 566, 563, 568, 618, 512, 619,
    ]),
    ("Panasonic テレビ 電源（受信した生データ）", [
        3495, 1725, 408, 462, 409, 1331, 462, 404, 461, 407, 462, 407, 465, 376, 492, 407, 460, 409,
        464, 376, 488, 408, 462, 408, 463, 377, 491, 407, 463, 1248, 437, 432, 490, 377, 493, 376, 497,
        374, 490, 406, 463, 376, 495, 402, 464, 381, 491, 376, 494, 1243, 438, 459, 411, 457, 463, 407,
        466, 376, 493, 402, 464, 405, 465, 377, 494, 402, 464, 1248, 439, 429, 440, 1298, 437, 1300,
        441, 1299, 438, 1300, 436, 432, 439, 434, 490, 1244, 438, 431, 440, 1298, 437, 1304, 434, 1301,
        440, 1298, 440, 430, 439, 1298, 439,
    ]),
    # 解析した値から作った信号（受信した生データと同じように動けば「解析できた」と言える）
    ("Panasonic テレビ 電源（バイト列から作成）", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x3D, 0xBD], t=437)),
    ("Panasonic テレビ 音量＋（バイト列から作成）", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x20, 0xA0], t=437)),
    ("Panasonic テレビ 音量－（バイト列から作成）", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x21, 0xA1], t=437)),
    ("I-O DATA レコーダー（バイト列から作成）", ir_encode.encode_nec([0x85, 0xE3, 0x3A, 0x17])),
]


def make_pwm():
    pwm = PWM(Pin(IR_TX_PIN))
    pwm.freq(CARRIER_HZ)
    pwm.duty_u16(0)
    return pwm


def send_raw(pwm, durations, duty_on):
    """durations のとおりに、マークは搬送波を出し、スペースは止める"""
    gc.collect()                                  # 送っている途中にメモリの片づけが走らないようにする
    state = machine.disable_irq()                 # 割り込みで待ち時間がずれないようにする（数十〜百数十 ms）
    try:
        deadline = time.ticks_us()
        for i in range(len(durations)):
            pwm.duty_u16(duty_on if i % 2 == 0 else 0)   # 偶数番目がマーク
            deadline = time.ticks_add(deadline, durations[i])
            while time.ticks_diff(deadline, time.ticks_us()) > 0:
                pass
    finally:
        pwm.duty_u16(0)
        machine.enable_irq(state)


def send(pwm, durations, repeat=1, carrier_hz=CARRIER_HZ):
    """同じ信号を repeat 回送る（家電によっては2回以上送ると反応しやすい）"""
    if len(durations) % 2 == 0:
        raise ValueError("durations はマークで終わる（奇数個）必要があります: {}個".format(len(durations)))
    pwm.freq(carrier_hz)
    duty_on = int(DUTY_MAX * DUTY_RATIO)
    for n in range(repeat):
        send_raw(pwm, durations, duty_on)
        if n + 1 < repeat:
            time.sleep_ms(REPEAT_GAP_MS)


def main():
    pwm = make_pwm()
    names = [name for name, _ in SIGNALS]
    print("送信の準備ができました（GP{}・{}Hz・デューティ {:.0%}）".format(IR_TX_PIN, CARRIER_HZ, DUTY_RATIO))
    try:
        while True:
            for i, name in enumerate(names):
                print("  {}: {}".format(i, name))
            choice = input("送る番号（q で終わる）> ").strip()
            if choice == "q":
                break
            if not choice.isdigit() or int(choice) >= len(names):
                print("番号が違います")
                continue
            name, durations = SIGNALS[int(choice)]
            send(pwm, durations)
            print("送りました:", name)
    except KeyboardInterrupt:
        pass
    finally:
        pwm.duty_u16(0)
        pwm.deinit()
        print("止めました")


if __name__ == "__main__":
    main()
