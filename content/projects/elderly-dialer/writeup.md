## Overview

**Elderly Dialer** (Arabic: هاتف المسنين) is an Android phone app for elderly people, including those who cannot read. Contacts appear as large photo cards: tap a face to call. Adding a new person takes a photo, a name, a number and one Save button.

App page with downloads: [elderlydialer.jaafarsaleh.dev](https://elderlydialer.jaafarsaleh.dev)

## Why I built it

I built it for my grandmother, who does not read. Standard phone apps assume the user can read: contacts are a list of small names, buttons are labelled with words, and one wrong tap opens a menu she cannot get out of. The same problems hit anyone who cannot see well. I could not find an app on Google Play that was this simple, so I made one.

Every design choice follows from that: big faces instead of names, few words, fixed colours, and settings tucked away for the family.

## Features

| Feature | What it does |
|---|---|
| Photo contact grid | Large photo cards, 3 across (2 in large mode). Tap to call, hold for 2 seconds to edit |
| Smart sections | Missed calls, Recent, Most called, then All contacts, each marked with an icon |
| Missed calls without reading | Round photos with a red ring and a badge showing how many times that person called |
| Big dial pad | Keys sized to the screen, matching contacts shown as faces, SIM picked by colour |
| Simple call screen | The caller's photo fills the screen, giant Answer and Decline buttons, a fixed red End Call button |
| Easy contact creation | Camera or gallery photo, cropped and resized automatically, with a duplicate-number warning |
| Caregiver settings | Theme, large grid, keypad sound and vibration, contact order, and Standard or Elderly modes |
| English and Arabic | Mirrored right-to-left layout and Arabic-Indic digit input |
| Private by design | No internet, no account, no analytics. Contacts stay in the phone's normal contact list |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Faces instead of names | A person who cannot read can still recognise a face | Every contact needs a photo to be useful |
| Be the default phone app | Lets the app show its own big incoming call and in-call screens | Needs phone and call log permissions, and Android 10 or newer |
| Hold for 2 seconds to edit | A shaky tap should call, never open a menu | Family members need to know about the long press |
| No internet at all | Nothing to break, nothing to leak | No cloud backup of settings |

## Tech stack

Kotlin, Jetpack Compose (Material 3), Navigation Compose, Hilt, Room, DataStore, Coil, kotlinx.serialization and libphonenumber. Calls go through Android's `InCallService` and Telecom APIs.

## Full write-up and code

Source and build steps: [github.com/j3farsale7/Elderly-Dialer](https://github.com/j3farsale7/Elderly-Dialer)
