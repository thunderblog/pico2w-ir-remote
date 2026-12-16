# pico2w-ir-remote

日本語 | [English](README.en.md)

Raspberry Pi Pico 2W（MicroPython）で、家の赤外線リモコンの信号を受信・解析して、同じ信号を送り返すプロジェクトです。

受信したパルスの長さから方式（NEC・家製協 AEHA・SONY）を見分け、データのバイト列を取り出します。
解析したバイト列から信号を作り直して送ると、Panasonic のテレビの電源や音量を操作できました。

しくみ・つまずいた所・乗り越え方は、Zenn の記事で解説しています。

**[Raspberry Pi Pico 2 W で家の赤外線リモコンを解析して、バイト列から作った信号でテレビをつけた](https://zenn.dev/thunder5178/articles/e8bfe1e8c74353)**

```mermaid
flowchart TD
  A[リモコン] -->|赤外線| B[受信機 GP18]
  B -->|"長さを記録 → ir_decode.py"| C[方式とバイト列<br>02 20 80 00 3D BD]
  C -->|"ir_encode.py → ir_send.py"| D[IR LED GP20]
  D -->|赤外線| E[テレビ]
```

## できること

- リモコンの信号を受信して、パルスの長さ（µs）と方式・データを表示する（OLED があれば OLED にも）
- 受信した信号を、そのまま送り返す
- 解析したバイト列から信号を作って送る
- ボタンを押して送る（PC につながずに使う）

SONY 方式は PC のテストだけで、実機では試していません。

## 動作を確認した環境

| 項目 | バージョン |
|---|---|
| マイコン | Raspberry Pi Pico 2 W |
| ファームウェア | MicroPython v1.26.1（2025-09-11） |
| 開発環境 | Thonny 4.1.7（Windows 11） |

## 部品

| 部品 | 用途 |
|---|---|
| Raspberry Pi Pico 2W | マイコン |
| Grove Shield for Pi Pico | Grove のモジュールをつなぐ（電圧スイッチは 3.3V） |
| Grove - Infrared Receiver v1.2 | 受信（38kHz の搬送波を取り除いて 0/1 を出す） |
| Grove - Infrared Emitter v1.2 | 送信（940nm の IR LED。光の広がりは ±17°） |
| Grove - OLED Display 0.96"（SSD1315・任意） | 方式とデータの表示 |
| Grove - Button（任意） | PC なしで送るとき |

## 配線

| 部品 | Grove ポート | GPIO |
|---|---|---|
| 赤外線受信機 | D18 | GP18 |
| IR LED（エミッタ） | D20 | GP20 |
| ボタン | D16 | GP16 |
| OLED | I2C0 | GP9（SCL）/ GP8（SDA）・0x3C |

受信機と IR LED は、Grove の基板の見た目がよく似ています。基板の印刷（Infrared Receiver / Infrared Emitter）を確かめてから挿してください。

## ファイル

| パス | 中身 | Pico に保存 |
|---|---|---|
| `src/ir_decode.py` | パルスの長さから方式を見分けて、データを取り出す | 必要 |
| `src/ir_encode.py` | バイト列からパルスの長さを作る（`ir_decode.py` の逆） | 必要 |
| `src/ir_capture.py` | 受信して表示する | 実行するだけなら不要 |
| `src/ir_send.py` | 一覧から選んで送る（PWM で 38kHz・デューティ1/3） | ボタンで送るときは必要 |
| `src/button_send.py` | ボタンを押したら送る。`main.py` という名前で保存すると PC なしで動く | `main.py` として |
| `src/check_ir_pin.py` | 受信機の信号がピンに来ているかだけを確かめる | 不要 |
| `tests/` | `ir_decode.py`・`ir_encode.py` のテスト（PC で実行） | 不要 |
| `docs/circuit/` | 搬送波の周波数を測るための回路図を描くスクリプト（Schemdraw）。これから試す内容で、実機では未確認 | 不要 |

OLED を使うときは、`ssd1306` ドライバも Pico に入れてください（Thonny のパッケージ管理、または `mpremote mip install ssd1306`）。

## 使い方

### 受信する

1. `ir_decode.py` を Pico に保存します
2. Thonny で `ir_capture.py` を実行し、受信機に向けてリモコンのボタンを1回押します

```
--- #1  パルス 99 個
durations = [3495, 1725, 408, 462, ...]
方式: AEHA T=437us 48bit data=02 20 80 00 3D BD
```

### 送る

1. `ir_decode.py`・`ir_encode.py` を Pico に保存します
2. Thonny で `ir_send.py` を実行し、送りたい信号の番号を入れます

送る信号は `ir_send.py` の `SIGNALS` に、受信した `durations` か、バイト列から作る式で追加します。

```python
# 受信した長さをそのまま送る
("リビングの照明", [3495, 1725, 408, 462, ...]),
# バイト列から作って送る（AEHA 方式）
("テレビ 電源", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x3D, 0xBD], t=437)),
```

最初から入っている信号は、作者の家の Panasonic のテレビと I-O DATA のレコーダーのものです。ほかの機器では、自分のリモコンを受信した値に置き換えてください。

### ボタンで送る（PC なし）

1. `ir_decode.py`・`ir_encode.py`・`ir_send.py` を Pico に保存します
2. `button_send.py` の `SEND_ORDER` に、送りたい信号の名前を書きます（`ir_send.py` の `SIGNALS` と同じ名前にします）
3. `button_send.py` を `main.py` という名前で Pico に保存します
4. モバイルバッテリーなどで電源を入れ、ボタンを押すと送ります

## うまく動かないとき

| 症状 | 確かめるところ |
|---|---|
| `No module named 'machine'` と出る | Thonny の右下のインタープリターを「MicroPython (Raspberry Pi Pico)」に切り替える |
| `ImportError` が出る | `ir_decode.py` などが Pico 本体に保存されているか（`import os; os.listdir("/")` で見られます） |
| 受信しない | 受信機と IR LED を取り違えていないか。`check_ir_pin.py` で信号がピンに来ているかを確かめる |
| 送っても反応しない | IR LED を家電の受光部へまっすぐ向ける（光の広がりは ±17°） |
| ボタンで送ると反応が安定しない | `button_send.py` の `REPEAT` が `1` か（続けて2回送ると、2回押したと受け取られることがあります） |

## わかったこと

| リモコン | 方式 | データ | メモ |
|---|---|---|---|
| Panasonic テレビ・電源 | AEHA（T≒437µs・48ビット） | `02 20 80 00 3D BD` | 5バイト目がボタン、6バイト目は 3〜5バイト目の XOR |
| Panasonic テレビ・音量＋ | AEHA | `02 20 80 00 20 A0` | |
| Panasonic テレビ・音量− | AEHA | `02 20 80 00 21 A1` | 音量＋の隣の番号 |
| I-O DATA レコーダー | NEC 形式（32ビット） | `85 E3 3A 17` | 時間の決まりは NEC。データは「コマンドとその反転」の形ではない |

Panasonic のテレビは、バイト列から作った信号で電源・音量を操作できました。

## テスト（PC）

```
python -m pip install pytest
python -m pytest
```

## 注意

- 自分の家の家電で試してください
- MicroPython の `dict` は書いた順に並ぶとは限りません。`ir_send.py` の信号の一覧はリストで持っています

## ライセンス

[MIT License](LICENSE)
