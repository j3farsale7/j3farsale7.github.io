## Overview

**Power's Back** (Arabic: إجت الكهربا!) is an Android alarm that wakes you up when the grid power comes back.

Leave the phone plugged into a wall socket, press the big red button and go to sleep. When the power returns, the phone starts charging and the app rings. A confirmation delay makes sure a short flicker does not wake you for nothing.

## Why I built it

Where I live, the power can be off for hours and come back for a short window in the middle of the night. My laptop battery died during an outage, and I realised what I needed was an alarm for when the power came back.

I built Power’s Back around a signal the phone already gets. If I leave it plugged in, it starts charging as soon as the electricity returns. The app uses that moment to wake me up so I can make use of the time the power is on.

## How I got it to users

I wanted to handle the whole release myself. I built the Android app and its website, published the APK on GitHub, and made a video for the site to show how the alarm works when the power comes back. I ran into regional publishing restrictions when I looked into Google Play, so I gave people a direct way to download the app.

## How it works

1. **Press the red button.** The app turns on and waits.
2. **Wait for the outage.** When the charger stops delivering power, the app arms itself and starts timing the outage.
3. **Power detected.** When charging starts again, the app waits for the confirmation delay (2 minutes by default) so a flicker does not fool it.
4. **Ring.** If the screen is off it rings right away. If you are using the phone, it shows a short countdown with a Skip button.
5. **Cycles.** Each real ring uses one cycle (1 to 5, or unlimited). When they run out, the button turns itself off.

## Features

| Feature | What it does |
|---|---|
| Flicker protection | Adjustable confirmation delay, from instant up to several minutes |
| Rings through silent mode | Uses the alarm audio channel and a full-screen alarm with Stop and Snooze |
| Voice alarms | Built-in Arabic and English voice clips picked at random, or any ringtone or sound file |
| Home sharing | One phone on a grid socket tells the other phones on the same Wi-Fi that the power is back |
| Outage log | Start time and length of every outage, with monthly totals and averages |
| Quick Settings tile | Turn the alarm on and off from the notification shade |
| Keeps running | Foreground service, restart after reboot, guided battery optimisation setup |
| Arabic and English | Switchable inside the app |
| Anonymous stats (opt-in) | Only an outage's start time, length and city, to build per-city totals |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Detect power through the charging port | Needs no extra hardware: any phone and charger work | The charger must be on a grid socket, not a UPS or solar inverter |
| Confirmation delay before ringing | Power often flickers on and off before it is stable | The alarm rings a little after the power is really back |
| Home sharing over the local Wi-Fi | Most home routers stay on during outages, so one phone can wake the whole house | Phones must be on the same network |
| Server only for config and opt-in stats | The alarm itself must work with no internet at all | Per-city stats depend on people opting in |

## Tech stack

Kotlin, Jetpack Compose, Android foreground services, Quick Settings tile API. The optional server is a Cloudflare Worker with D1 and KV for remote config and anonymous outage stats.

## Full write-up and code

Source, build steps and the full product spec: [github.com/j3farsale7/Power_s-Back](https://github.com/j3farsale7/Power_s-Back)
