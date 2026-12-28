# Inkbird Passive BLE

A simple, unofficial Home Assistant integration for monitoring the **Inkbird ISC-027BW** BBQ controller over Bluetooth.

Entirely vibe-coded while smoking a 5 kg brisket.

I wanted an easy way to check the temperatures inside my kamado without having to open the Inkbird app. Turns out the Inkbird constantly broadcasts temperatures and other useful information over Bluetooth.

Coincidentally, I already had a Shelly RGBW PM controlling some LED lights near the grill, which was happily picking up those broadcasts.

There are other integrations that allow you to change temperature targets, set alarms, etc. I'm quite happy to use the Inkbird app for that. I just wanted the readings in Home Assistant.

That's how this project was born. I can't take much credit for it as ChatGPT did all the coding.

The brisket turned out well too. :)

## What does it do?

- Pit temperature and all three food probes
- Target pit temperature
- Fan status and output percentage
- Bluetooth signal strength and a few diagnostic sensors

**Monitoring only.** No pairing, cloud account, API keys or additional apps required. Everything runs locally.

## What do I need?

- An Inkbird ISC-027BW
- Home Assistant 2026.12 or newer with Bluetooth enabled
- A Bluetooth receiver within range of your Inkbird

I've tested it with a Shelly Plus RGBW PM and an ESPHome Bluetooth Proxy. Other compatible Bluetooth receivers may work too.

## Installation

### HACS

1. Open HACS → three dots → **Custom repositories**.
2. Add `https://github.com/Armadillo1/ha-inkbird-passive` as an **Integration**.
3. Search for **Inkbird Passive BLE**, download and restart Home Assistant.

### Manual

Copy the `custom_components/inkbird_s27` folder into your Home Assistant `custom_components` directory and restart.

## Setup

1. Switch on your Inkbird and plug in the pit probe.
2. Go to **Settings → Devices & services**.
3. If automatically discovered, click **Add**. Otherwise, select **Add integration → Inkbird Passive BLE**.
4. Select your Inkbird (Bluetooth name `S27`).

That's it. Check that the temperatures match those on your Inkbird display.

## Troubleshooting

**Can't find your Inkbird?**

Check whether `S27` appears in the [Bluetooth advertisement monitor](https://my.home-assistant.io/redirect/bluetooth_advertisement_monitor). Make sure your Bluetooth receiver is within range and try disconnecting the Inkbird app.

**Inkbird detected but no temperatures?**

Enable **Active scanning** under Settings → Connectivity → Bluetooth → Adapters. Despite the name of this integration, some receivers need active scanning to pick up all the data.

Sensors become unavailable after two minutes without fresh readings.

## Feedback

This is a beta release, tested on my own ISC-027BW. If you try it, I'd love to hear whether it works for you, particularly with different Bluetooth receivers or Inkbird models.

[Report an issue](https://github.com/Armadillo1/ha-inkbird-passive/issues)

Thanks to the [Inkbird Smoker Controller](https://github.com/thijs0529/Inkbird-Smoker-Controller) project for helping make sense of the Bluetooth data.

[MIT licence](LICENSE)
