"""
PC につながず、Grove のボタンを押したら赤外線の信号を送る - Pico 2W（MicroPython）

使い方
  - このファイルを Pico に「main.py」という名前で保存すると、電源（モバイルバッテリーなど）を入れただけで動く
  - ボタンを押すたびに、SEND_ORDER の信号を順番に送る（生データ → バイト列から作成 → 生データ …）
  - 送ったら、Pico の基板の LED が一瞬光る。OLED があれば、何回目に何を送ったかを出す
  - PC につないで止めたいときは、Thonny の停止ボタン（Ctrl+C）

配線（Grove Shield for Pi Pico）
  - Grove ボタン          : D16 ポート（GP16）
  - Grove IR LED（エミッタ）: D20 ポート（GP20・ir_send.py の IR_TX_PIN）
  - Grove OLED（任意）    : I2C0 ポート（GP9/GP8・0x3C）

Pico に入れておくもの
  ir_decode.py・ir_encode.py・ir_send.py（信号の一覧をリストにした新しい版）
"""

import time

from machine import I2C, Pin

import ir_send

# ── 設定 ─────────────────────────────────────────────
BUTTON_PIN = 16
BUTTON_PRESSED = 1          # Grove のボタンは押すと 1（逆なら 0 にする）
DEBOUNCE_MS = 50            # チャタリング（接点のばたつき）を無視する時間
REPEAT = 2                  # 1回押したら同じ信号を何回送るか（届きにくいときは増やす）
LED_ON_MS = 150

# ボタンを押すたびに、この順番で送る（ir_send.SIGNALS の名前）
SEND_ORDER = (
    "I-O DATA レコーダー（受信した生データ）",
    "I-O DATA レコーダー（バイト列から作成）",
)

# OLED に出す短い名前（OLED の文字は英数字だけ）
SHORT_NAMES = {
    "I-O DATA レコーダー（受信した生データ）": "IODATA raw",
    "I-O DATA レコーダー（バイト列から作成）": "IODATA bytes",
}

OLED_ADDRESS = 0x3C
OLED_I2C_ID, OLED_SCL_PIN, OLED_SDA_PIN = 0, 9, 8


def open_oled():
    try:
        import ssd1306
        i2c = I2C(OLED_I2C_ID, scl=Pin(OLED_SCL_PIN), sda=Pin(OLED_SDA_PIN), freq=400_000)
        if OLED_ADDRESS not in i2c.scan():
            return None
        return ssd1306.SSD1306_I2C(128, 64, i2c, addr=OLED_ADDRESS)
    except ImportError:
        return None


def show(oled, lines):
    if oled is None:
        return
    oled.fill(0)
    for row, text in enumerate(lines[:8]):
        oled.text(text[:16], 0, row * 8)
    oled.show()


def wait_press(button):
    """押されて、離されるまで待つ（チャタリングを無視する）"""
    while button.value() != BUTTON_PRESSED:
        time.sleep_ms(5)
    time.sleep_ms(DEBOUNCE_MS)
    while button.value() == BUTTON_PRESSED:
        time.sleep_ms(5)
    time.sleep_ms(DEBOUNCE_MS)


def main():
    signals = dict(ir_send.SIGNALS)
    for name in SEND_ORDER:
        if name not in signals:
            raise ValueError("ir_send.py に信号がありません（新しい版か確かめる）: " + name)

    button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_DOWN)
    led = Pin("LED", Pin.OUT)
    pwm = ir_send.make_pwm()
    oled = open_oled()
    show(oled, ["IR button send", "", "Press button"])
    print("ボタンを押すと送ります（GP{}）".format(BUTTON_PIN))

    count = 0
    try:
        while True:
            wait_press(button)
            name = SEND_ORDER[count % len(SEND_ORDER)]
            count += 1
            led.on()
            ir_send.send(pwm, signals[name], repeat=REPEAT)
            time.sleep_ms(LED_ON_MS)
            led.off()
            print("#{} 送りました: {}".format(count, name))
            show(oled, ["IR button send", "", "#{}".format(count), SHORT_NAMES.get(name, "sent")])
    except KeyboardInterrupt:
        pass
    finally:
        pwm.duty_u16(0)
        pwm.deinit()
        led.off()
        show(oled, [])
        print("止めました")


main()
