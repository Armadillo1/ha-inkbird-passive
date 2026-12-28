# Inkbird Passive BLE

Read the **Inkbird ISC-027BW (Bluetooth name `S27`)** in Home Assistant without pairing, connecting to the controller, or signing into a cloud account. This unofficial integration listens for Bluetooth Low Energy advertisements. It cannot change fan settings or temperature targets.

**Public beta · 1.4.0b1.** The underlying decoder was used with one ISC-027BW. Discovery, multiple controllers and different firmware revisions need community testing. No other model is claimed to work.

## Before you start

- Home Assistant Core **2026.12.0 or newer** with Bluetooth configured. Earlier versions are unverified; this integration needs per-packet raw Bluetooth data.
- A nearby scanner that forwards raw advertisements. The original setup received readings through a Shelly Plus RGBW PM and an ESPHome Bluetooth proxy.
- Select **Settings → Connectivity → Bluetooth → Adapters**. Set a nearby receiver to **Active** scanning if readings are intermittent. On Shelly, the option is also under **Devices & services → Shelly → the device's cogwheel**.

“Passive” means this integration never opens a GATT connection. **Active scanning** lets the scanner request extra advertisement data without connecting. A scanner can hear the name `S27` without receiving the temperatures.

## Install

### HACS custom repository

1. In HACS, open the three-dot menu → **Custom repositories**.
2. Enter `https://github.com/Armadillo1/ha-inkbird-passive`, select **Integration** and add it.
3. Find **Inkbird Passive BLE**, download it and restart Home Assistant Core.

### Manual

Download and extract the repository. Copy only `custom_components/inkbird_s27/` into your Home Assistant configuration's `custom_components/` directory. Confirm `custom_components/inkbird_s27/manifest.json` exists, then restart Core.

## Identify your controller

1. Power on your Inkbird and plug in the pit probe. Disconnect the phone app's Bluetooth session if the controller stops advertising while connected.
2. Open the [Bluetooth advertisement monitor](https://my.home-assistant.io/redirect/bluetooth_advertisement_monitor). Find **S27** with service `0000fff0-0000-1000-8000-00805f9b34fb`.
3. Copy **address** (the Inkbird), **not source** (the scanner). One Inkbird can appear through several scanners.
4. Under **Settings → Devices & services**, accept the matching discovered device, or choose **Add integration → Inkbird Passive BLE**. Select the matching address. The list shows signal strength and a pit reading when available.
5. If several S27s appear, compare the temperature on the controller display. If unsure, power off the other controllers when safe, check which address keeps broadcasting, then reopen setup. Don't rely on the strongest signal alone.
6. If the list is empty, enter the controller's Bluetooth address manually. This checks the address format only; no sensors will report until matching data arrives. Repeat setup for another controller.

Check the pit and probe order against the physical display before relying on the readings. Each new device name ends with the last two address pairs. Rename it in Home Assistant if desired.

## What you get

| Reading | Meaning |
| --- | --- |
| Pit, Probe 1, Probe 2, Probe 3 | Four measured temperatures. Unplugged probes are unavailable. |
| Pit target | Setpoint reported by the controller. |
| Fan control | Read-only indication of whether regulation is enabled. |
| Fan output | Commanded percentage, not RPM. Enabled at 0% means idle. |
| Bluetooth receiver, Signal strength | Last scanner and RSSI, even for packets without measurements. |
| Last advertisement | Last packet heard from the address. |
| Last valid temperature packet | Last decoded frame with at least one measured temperature. |
| Data update interval | Seconds between those receptions across all scanners. Multiple scanners can receive the same transmission. |

Cooking readings expire after **120 seconds** without a decodable frame. Diagnostic timestamps remain visible. Under the integration's **Configure** cogwheel, set **Repeat interval** to 0–3600 seconds (default 30). Changes are immediate. Unchanged measurements are recorded on the first fresh sample after the interval; 0 records changes only. This does not change the transmitter's rate. Frequent diagnostics can increase recorder storage.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No S27 in the picker | Check the advertisement monitor, scanner range and name/service. Already configured addresses are excluded. |
| Last advertisement updates but temperatures don't | Enable Active scanning and verify the receiver forwards raw manufacturer data. Check **Last valid temperature packet**. |
| No advertisements | Confirm the address, power, scanner and whether another app is connected. |
| Wrong controller | Remove the incorrect entry and add the correct Bluetooth address. |

### Reporting a problem

[Open an issue](https://github.com/Armadillo1/ha-inkbird-passive/issues) with your model, firmware, HA version, receiver, scan mode, displayed values and which timestamps advance. Redact device addresses and identifiers, including identifiers embedded in raw packet bytes. Never post credentials or unedited diagnostics.

## Development

From the repository root run `python3 -m unittest discover -s tests -v`. Tests use synthetic frames. The decoder reads the 22-byte manufacturer payload including the two bytes often presented as the manufacturer ID. It uses four little-endian tenths-of-°F words at offsets 0–7, output at 8, regulation at 9 and target at 11–12. The mapping is inferred, not a vendor specification.

Thanks to the [Inkbird Smoker Controller](https://github.com/thijs0529/Inkbird-Smoker-Controller) project for useful protocol context. This project is independent of Inkbird and Home Assistant. [MIT licence](LICENSE).
