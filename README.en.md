# pico2w-ir-remote

[日本語](README.md) | English

A Raspberry Pi Pico 2 W (MicroPython) project that receives and decodes the signals of household infrared remote controls, then sends the same signals back.

It identifies the protocol (NEC, AEHA, or SONY) from the received pulse lengths and extracts the data bytes.
By rebuilding a signal from the decoded bytes and sending it, I was able to turn a Panasonic TV on and off and change its volume.

How it works, where I got stuck, and how I got past it are explained in this Zenn article (English version, machine-translated by Zenn):

**[Analyzing Home Infrared Remote Controls with Raspberry Pi Pico 2 W and Turning On a TV with a Signal Built from the Byte Sequence](https://zenn.dev/thunder5178/articles/e8bfe1e8c74353?locale=en)**

> Note: Comments in the code and messages printed by the scripts are in Japanese.

```mermaid
flowchart TD
  A[Remote control] -->|Infrared| B[Receiver GP18]
  B -->|"Record pulse lengths → ir_decode.py"| C[Protocol and bytes<br>02 20 80 00 3D BD]
  C -->|"ir_encode.py → ir_send.py"| D[IR LED GP20]
  D -->|Infrared| E[TV]
```

## Features

- Receive a remote control signal and show the pulse lengths (µs), protocol, and data (also on an OLED, if connected)
- Send a received signal back as-is
- Build a signal from decoded bytes and send it
- Send a signal with a push button (no PC needed)

The SONY protocol has only been tested on a PC, not on real hardware.

## Tested environment

| Item | Version |
|---|---|
| Microcontroller | Raspberry Pi Pico 2 W |
| Firmware | MicroPython v1.26.1 (2025-09-11) |
| IDE | Thonny 4.1.7 (Windows 11) |

## Parts

| Part | Purpose |
|---|---|
| Raspberry Pi Pico 2 W | Microcontroller |
| Grove Shield for Pi Pico | Connects the Grove modules (set the voltage switch to 3.3V) |
| Grove - Infrared Receiver v1.2 | Receiving (removes the 38kHz carrier and outputs 0/1) |
| Grove - Infrared Emitter v1.2 | Sending (940nm IR LED, ±17° beam angle) |
| Grove - OLED Display 0.96" (SSD1315, optional) | Shows the protocol and data |
| Grove - Button (optional) | For sending without a PC |

## Wiring

| Part | Grove port | GPIO |
|---|---|---|
| IR receiver | D18 | GP18 |
| IR LED (emitter) | D20 | GP20 |
| Button | D16 | GP16 |
| OLED | I2C0 | GP9 (SCL) / GP8 (SDA), 0x3C |

The Grove receiver and emitter boards look very similar. Check the label printed on the board (Infrared Receiver / Infrared Emitter) before plugging them in.

## Files

| Path | Description | Save to Pico |
|---|---|---|
| `src/ir_decode.py` | Identifies the protocol from pulse lengths and extracts the data | Required |
| `src/ir_encode.py` | Builds pulse lengths from bytes (the reverse of `ir_decode.py`) | Required |
| `src/ir_capture.py` | Receives and prints signals | Not needed if you only run it |
| `src/ir_send.py` | Sends a signal chosen from a list (38kHz PWM, 1/3 duty cycle) | Required for button sending |
| `src/button_send.py` | Sends when the button is pressed. Save it as `main.py` to run without a PC | As `main.py` |
| `src/check_ir_pin.py` | Only checks that the receiver's signal reaches the pin | Not needed |
| `tests/` | Tests for `ir_decode.py` and `ir_encode.py` (run on a PC) | Not needed |
| `docs/circuit/` | Script (Schemdraw) that draws a circuit for measuring the carrier frequency. Planned work, not yet verified on hardware | Not needed |

To use the OLED, also install the `ssd1306` driver on the Pico (via Thonny's package manager, or `mpremote mip install ssd1306`).

## Usage

### Receive

1. Save `ir_decode.py` to the Pico
2. Run `ir_capture.py` in Thonny, point the remote at the receiver, and press a button once

```
--- #1  パルス 99 個
durations = [3495, 1725, 408, 462, ...]
方式: AEHA T=437us 48bit data=02 20 80 00 3D BD
```

(`パルス 99 個` = 99 pulses, `方式` = protocol)

### Send

1. Save `ir_decode.py` and `ir_encode.py` to the Pico
2. Run `ir_send.py` in Thonny and enter the number of the signal to send

Add signals to `SIGNALS` in `ir_send.py`, either as received `durations` or as an expression that builds them from bytes.

```python
# Send the received lengths as-is
("Living room light", [3495, 1725, 408, 462, ...]),
# Build from bytes and send (AEHA protocol)
("TV power", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x3D, 0xBD], t=437)),
```

The signals included by default are for the author's Panasonic TV and I-O DATA recorder. For other devices, replace them with the values you receive from your own remote.

### Send with a button (no PC)

1. Save `ir_decode.py`, `ir_encode.py`, and `ir_send.py` to the Pico
2. Write the names of the signals to send in `SEND_ORDER` in `button_send.py` (use the same names as in `SIGNALS` in `ir_send.py`)
3. Save `button_send.py` to the Pico as `main.py`
4. Power the Pico from a mobile battery or similar, and press the button to send

## Troubleshooting

| Symptom | What to check |
|---|---|
| `No module named 'machine'` | Switch the interpreter in the bottom-right corner of Thonny to "MicroPython (Raspberry Pi Pico)" |
| `ImportError` | Make sure `ir_decode.py` and the other files are saved on the Pico itself (check with `import os; os.listdir("/")`) |
| Nothing is received | Make sure the receiver and IR LED are not swapped. Use `check_ir_pin.py` to see whether the signal reaches the pin |
| The device does not respond | Point the IR LED straight at the device's IR sensor (the beam angle is ±17°) |
| Button sending is unreliable | Make sure `REPEAT` in `button_send.py` is `1` (sending twice in a row can be taken as two presses) |

## Findings

| Remote | Protocol | Data | Notes |
|---|---|---|---|
| Panasonic TV, power | AEHA (T≈437µs, 48 bits) | `02 20 80 00 3D BD` | Byte 5 is the button; byte 6 is the XOR of bytes 3–5 |
| Panasonic TV, volume up | AEHA | `02 20 80 00 20 A0` | |
| Panasonic TV, volume down | AEHA | `02 20 80 00 21 A1` | The number next to volume up |
| I-O DATA recorder | NEC format (32 bits) | `85 E3 3A 17` | NEC timing, but the data is not in the "command + inverted command" form |

The Panasonic TV could be turned on/off and its volume changed with signals built from the bytes.

## Tests (PC)

```
python -m pip install pytest
python -m pytest
```

## Notes

- Try this with your own home appliances
- In MicroPython, a `dict` does not always keep insertion order, so the signal list in `ir_send.py` is a list

## License

[MIT License](LICENSE)
