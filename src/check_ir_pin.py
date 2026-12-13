from machine import Pin
import time

IR_PIN = 18          # 受信機を挿したポートの GP 番号（D18 → 18）
REPORT_MS = 1000     # 1秒ごとに、その1秒で何回変わったかを出す

p = Pin(IR_PIN, Pin.IN, Pin.PULL_UP)
last = p.value()
changes = 0
start = time.ticks_ms()
print("GP{} の今の値: {}（ふだんは 1 のはず）".format(IR_PIN, last))
print("リモコンのボタンを押してください。Ctrl+C で止めます。")

try:
    while True:
        v = p.value()
        if v != last:
            changes += 1
            last = v
        if time.ticks_diff(time.ticks_ms(), start) >= REPORT_MS:
            print("この1秒で変化 {} 回・今の値 {}".format(changes, last))
            changes = 0
            start = time.ticks_ms()
except KeyboardInterrupt:
    print("止めました")