"""
赤外線リモコンの信号を受信して、パルスの長さ（µs）と方式を表示する - Pico 2W（MicroPython）

配線（Grove Shield for Pi Pico）
  - Grove 赤外線受信機 v1.2 : D18 ポート（空いているデジタルポート。挿したポートの番号に IR_RX_PIN を合わせる）
  - Grove OLED（任意）       : I2C0 ポート（GP9=SCL / GP8=SDA・0x3C。なければシェルだけに出す）

事前準備
  - ir_decode.py を Pico 本体に保存しておく
  - OLED を使うなら ssd1306 ドライバ（Thonny のパッケージ管理 / mpremote mip install ssd1306）

使い方
  実行してから、受信機に向けてリモコンのボタンを1回押す。
  1回押すごとに、パルスの長さの一覧と、見分けた方式がシェルに出る。Ctrl+C で止める。
"""

import array
import time

import machine
from machine import I2C, Pin

import ir_decode

# ── 設定 ─────────────────────────────────────────────
IR_RX_PIN = 18              # 受信機を挿した Grove ポートの GP 番号
MAX_EDGES = 1024            # 1回で記録できる変化の数（エアコンなど長い信号用に多め）
FRAME_GAP_US = 15_000       # この時間変化がなければ、1回分の信号が終わったとみなす
POLL_MS = 5

OLED_ADDRESS = 0x3C
OLED_I2C_ID, OLED_SCL_PIN, OLED_SDA_PIN = 0, 9, 8
OLED_WIDTH, OLED_HEIGHT = 128, 64
OLED_CHARS = 16             # 1行の文字数（8px フォント）
OLED_LINES = 8

# ── 受信（割り込み）──────────────────────────────────
# 割り込みの中ではメモリを確保できないので、記録用の配列は先に用意する
edge_times = array.array("L", [0] * MAX_EDGES)
edge_count = 0
overflow = False


def on_edge(pin):
    """受信機の出力が変わるたびに、その時刻（µs）を記録する（hard 割り込み）"""
    global edge_count, overflow
    if edge_count < MAX_EDGES:
        edge_times[edge_count] = time.ticks_us()
        edge_count += 1
    else:
        overflow = True


def take_frame():
    """1回分の信号が終わっていれば、パルスの長さの一覧を返す。まだなら None"""
    global edge_count, overflow
    if edge_count == 0:
        return None
    last = edge_times[edge_count - 1]
    if time.ticks_diff(time.ticks_us(), last) < FRAME_GAP_US:
        return None
    state = machine.disable_irq()   # 写している途中で割り込みが入らないようにする
    n = edge_count
    times = edge_times[:n]
    was_overflow = overflow
    edge_count = 0
    overflow = False
    machine.enable_irq(state)
    # 受信機の出力はふだん High。最初の変化（High→Low）からがマーク、次がスペース…と交互に並ぶ
    durations = [time.ticks_diff(times[i + 1], times[i]) for i in range(n - 1)]
    return durations, was_overflow


# ── OLED（あれば使う）────────────────────────────────
def open_oled():
    try:
        import ssd1306
        i2c = I2C(OLED_I2C_ID, scl=Pin(OLED_SCL_PIN), sda=Pin(OLED_SDA_PIN), freq=400_000)
        if OLED_ADDRESS not in i2c.scan():
            return None
        return ssd1306.SSD1306_I2C(OLED_WIDTH, OLED_HEIGHT, i2c, addr=OLED_ADDRESS)
    except ImportError:
        return None


def show_oled(oled, text):
    if oled is None:
        return
    # OLED の 8px フォントは英数字だけなので、日本語は出さない
    ascii_text = "".join(c if ord(c) < 128 else "?" for c in text)
    lines = [ascii_text[i:i + OLED_CHARS] for i in range(0, len(ascii_text), OLED_CHARS)]
    oled.fill(0)
    for row, line in enumerate(lines[:OLED_LINES]):
        oled.text(line, 0, row * 8)
    oled.show()


# ── メイン ───────────────────────────────────────────
def main():
    rx = Pin(IR_RX_PIN, Pin.IN, Pin.PULL_UP)
    rx.irq(handler=on_edge, trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, hard=True)
    oled = open_oled()
    show_oled(oled, "IR ready. Press a remote button.")
    print("受信待ち（GP{}）。リモコンのボタンを1回押してください。Ctrl+C で止めます。".format(IR_RX_PIN))

    frame_no = 0
    try:
        while True:
            got = take_frame()
            if got is None:
                time.sleep_ms(POLL_MS)
                continue
            durations, was_overflow = got
            frame_no += 1
            result = ir_decode.decode(durations)
            text = ir_decode.describe(result)
            print("--- #{}  パルス {} 個{}".format(
                frame_no, len(durations), "（記録があふれました）" if was_overflow else ""))
            print("durations =", durations)
            print("方式:", text)
            show_oled(oled, text)
    except KeyboardInterrupt:
        rx.irq(handler=None)
        show_oled(oled, "")
        print("止めました")


if __name__ == "__main__":
    main()
