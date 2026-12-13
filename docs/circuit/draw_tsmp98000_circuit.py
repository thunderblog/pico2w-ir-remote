"""
TSMP98000（赤外線リモコンの搬送波を出す受信モジュール）と Raspberry Pi Pico 2W の配線図を描く。

回路は TSMP98000 データシート（Vishay・Rev.1.0）の APPLICATION CIRCUIT どおり。
  R1 = 100Ω、C1 = 4.7µF : 電源のノイズを抑える
  R2 = 4.7kΩ             : OUT のプルアップ（立ち上がりを速くする）

使い方:
  pip install schemdraw matplotlib
  python draw_tsmp98000_circuit.py            # tsmp98000_circuit.svg / .png を書き出す
  python draw_tsmp98000_circuit.py --gpio 20  # GPIO の番号を変える
"""

import argparse
from pathlib import Path

import schemdraw
import schemdraw.elements as elm

# PNG も書き出すため matplotlib で描く（日本語のラベルは使わないので標準フォントでよい）
schemdraw.use("matplotlib")

# ── 部品の値 ─────────────────────────────────────────
R1_LABEL = "R1\n100Ω"
R2_LABEL = "R2\n4.7kΩ"
C1_LABEL = "C1\n4.7µF"
DEFAULT_GPIO = 20

# ── 配置（schemdraw の単位）───────────────────────────
UNIT = 3.0          # 部品1つ分の長さ
TSMP_EDGEPAD_H = 0.9
# TSMP98000 の VS・GND のピン先が、Pico の 3V3・GND と同じ高さに来る間隔
# （Ic の上下のピン先は「1.6 + edgepadH / 2」の位置になる。schemdraw 0.23 で実測）
PICO_PIN_SPACING = 1.6 + TSMP_EDGEPAD_H / 2
FONT_SIZE = 12
OUTPUT_DPI = 200    # PNG の解像度


def draw(gpio: int) -> schemdraw.Drawing:
    """
    線が交わらないよう、TSMP98000 は VS を上・GND を下・OUT を左に出し、
    C1 は TSMP98000 の右側で VS と GND をつなぐ。
    """
    d = schemdraw.Drawing(unit=UNIT, fontsize=FONT_SIZE, show=False)

    # 左: Pico 2W（使うピンだけ）
    pico = d.add(elm.Ic(
        pins=[
            elm.IcPin(name="3V3", side="right", slot="3/3"),
            elm.IcPin(name=f"GP{gpio}", side="right", slot="2/3"),
            elm.IcPin(name="GND", side="right", slot="1/3"),
        ],
        edgepadW=2.8, edgepadH=0.8, pinspacing=PICO_PIN_SPACING, leadlen=0.6,
        label="Raspberry Pi\nPico 2W", lblsize=FONT_SIZE, lblofst=(-0.6, 0),
    ))

    # OUT の線（真ん中）: GP → R2 の下端 → TSMP98000 の OUT
    d.add(elm.Line().at(pico[f"GP{gpio}"]).right(UNIT * 0.7))
    node_out = d.add(elm.Dot())
    d.add(elm.Line().right(UNIT * 1.6))
    tsmp = d.add(elm.Ic(
        pins=[
            elm.IcPin(name="OUT", pin="1", side="left"),
            elm.IcPin(name="VS", pin="3", side="top"),
            elm.IcPin(name="GND", pin="2", side="bottom"),
        ],
        edgepadW=2.6, edgepadH=TSMP_EDGEPAD_H, leadlen=0.6,
        label="TSMP98000", lblsize=FONT_SIZE, lblofst=(0.5, -0.6),
    ).anchor("OUT"))

    # R2: 3.3V と OUT の間（プルアップ）
    d.add(elm.Resistor().at(node_out.center).up().toy(pico["3V3"]).label(R2_LABEL, loc="bottom"))
    node_r2_top = d.add(elm.Dot())
    d.add(elm.Line().at(pico["3V3"]).tox(node_r2_top.center))

    # 3.3V の線（上）: R1 を通って VS へ。VS より上の高さで右へ回す
    d.add(elm.Resistor().at(node_r2_top.center).right().label(R1_LABEL, loc="top"))
    d.add(elm.Line().tox(tsmp["VS"]))
    node_vs_top = d.add(elm.Dot())
    d.add(elm.Line().at(node_vs_top.center).toy(tsmp["VS"]))

    # GND の線（下）: Pico の GND → TSMP98000 の GND の真下
    d.add(elm.Line().at(pico["GND"]).right(UNIT * 0.7))
    node_gnd_left = d.add(elm.Dot())
    d.add(elm.Ground().at(node_gnd_left.center))
    d.add(elm.Line().at(node_gnd_left.center).tox(tsmp["GND"]))
    node_gnd = d.add(elm.Dot())
    d.add(elm.Line().at(node_gnd.center).toy(tsmp["GND"]))

    # C1: TSMP98000 の右側で VS と GND をつなぐ
    c1_x = tsmp["VS"][0] + UNIT * 1.2
    d.add(elm.Line().at(node_vs_top.center).tox(c1_x))
    d.add(elm.Capacitor(polar=True).down().toy(node_gnd.center).label(C1_LABEL, loc="bottom"))
    d.add(elm.Line().tox(node_gnd.center))
    return d


def main() -> None:
    parser = argparse.ArgumentParser(description="TSMP98000 と Pico 2W の配線図を描く")
    parser.add_argument("--gpio", type=int, default=DEFAULT_GPIO, help="OUT をつなぐ GPIO の番号")
    parser.add_argument("--out", type=Path, default=Path("tsmp98000_circuit"), help="出力ファイル名（拡張子なし）")
    args = parser.parse_args()

    drawing = draw(args.gpio)
    for ext in ("svg", "png"):
        path = args.out.with_suffix("." + ext)
        drawing.save(str(path), dpi=OUTPUT_DPI)
        print("書き出しました:", path)


if __name__ == "__main__":
    main()
