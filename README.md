# pico2w-ir-remote

Raspberry Pi Pico 2W（MicroPython）で、家の赤外線リモコンの信号を受信・解析して、同じ信号を送り返すプロジェクトです。

受信したパルスの長さから方式（NEC・家製協 AEHA・SONY）を見分け、データのバイト列を取り出します。
解析したバイト列から信号を作り直して送ると、Panasonic のテレビの電源や音量を操作できました。

## できること

- リモコンの信号を受信して、パルスの長さ（µs）と方式・データを表示する（OLED があれば OLED にも）
- 受信した信号を、そのまま送り返す
- 解析したバイト列から信号を作って送る
- ボタンを押して送る（PC につながずに使う）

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
| `docs/circuit/` | 回路図（Schemdraw）。搬送波を測る TSMP98000 の配線 | 不要 |
| `captures/` | 受信した結果の記録 | 不要 |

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
