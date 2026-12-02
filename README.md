# Triband UI for Bitwig

A hardware-style control surface for Linux that turns three of Bitwig Studio's own **Compressor+** devices into a three-band compressor you can play like a piece of studio gear: big knobs, stereo and mid/side modes, per-band solo, presets and moving VU meters.

Triband UI makes no sound itself. It is a PyQt5 window that sends MIDI to Bitwig, and all audio processing happens in Bitwig's built-in devices. It was built for the master bus.

Bitwig follows you: when you turn a knob in a band, Bitwig automatically shows that band's Compressor+, so you see the gain reduction, the curve and the meters while you turn.

![Triband UI](docs/screenshot.png)

## Features

- Three bands (Low, Mid, High) with Threshold, Attack, Release, Ratio, Knee, Relax, Auto Timing, Character, GR Mode, VCA Color, Input, Make-up and band Gain
- **Follows you in Bitwig:** turn a knob in a band and Bitwig shows that band's Compressor+ in the device panel, in Stereo, Mid and Side mode.
- Low and High crossover frequencies
- **BIG** (low band): makes the compressor less sensitive to low end, keeping a thick bottom
- **AIR** (high band): a gentle high-shelf lift after compression
- **STATUS** per band: MUTE / ON / BYPASS
- **SOLO** per band, also across Mid and Side
- **STEREO / MID / SIDE** modes, each with its own complete set of settings
- Input gain, output gain and wet/dry mix
- Presets: open, save and save as (one file per project if you like)
- VU meters driven by Bitwig's master track level
- Settings are remembered between sessions

How to use it on a mix, control by control, with recipes: see the **[User Manual](MANUAL.md)**.

## Requirements

- Linux with ALSA (tested on Deepin 25, Debian based)
- Bitwig Studio (controller API 17 or later)
- Python 3, PyQt5, mido, python-rtmidi, alsa-utils
- The `snd-virmidi` kernel module (virtual MIDI device)

## Installation

### Debian, Ubuntu, Deepin and similar

Download the `.deb` file from the [Releases](../../releases) page and install it:

```bash
sudo dpkg -i triband-ui_1.0.3_all.deb
sudo apt install -f
```

The package installs the program, a menu entry, the Bitwig meter and focus scripts and two small configuration files that load the virtual MIDI module at boot with a single device (`midi_devs=1`). Load it once now so you don't have to reboot:

```bash
sudo modprobe snd-virmidi midi_devs=1
```

Start **Triband UI** from the application menu or with `triband-ui` in a terminal.

### From source

```bash
sudo apt install python3-pyqt5 python3-mido python3-rtmidi alsa-utils
sudo modprobe snd-virmidi midi_devs=1
python3 triband_ui.py
```

### Building the package

```bash
./build-deb.sh
```

The script copies `triband_ui.py` and `TribandUIMeter.control.js` into `triband-ui-deb/`, sets the file permissions and builds `triband-ui_<version>_all.deb` in the repository root. The version is read from `triband-ui-deb/DEBIAN/control`. Edit the program files in the repository root only; the copies in `triband-ui-deb/` are overwritten on every build.

## Setting up Bitwig

| Bitwig controller | Port | Direction | What it does |
|---|---|---|---|
| Generic MIDI Keyboard | Virtual Raw MIDI/1 | Into Bitwig | Receives the knobs and buttons from Triband UI. All your mappings belong to this controller. |
| Triband UI Meter | Virtual Raw MIDI/2 | Out of Bitwig | Sends the master track level back to the VU meters. |
| Triband UI Focus | Virtual Raw MIDI/2 | Into Bitwig | Shows the Compressor+ of the band you are turning in the device panel. |

![How the three controllers look in Bitwig's Settings → Controllers when everything is set up.](docs/controllers.png)

*How the three controllers look in Bitwig's Settings → Controllers when everything is set up.*

Without the first, Triband UI controls nothing. Without the second, everything works except the VU meters. Without the third, everything works, but Bitwig does not follow you to the band you are working on.

### 1. The control connection

Triband UI connects itself to the first *Virtual Raw MIDI* device when it starts.

In Bitwig: **Settings → Controllers → Add Controller → Generic → Generic MIDI Keyboard**, and choose **Virtual Raw MIDI/1** as MIDI input.

Set **Takeover mode** to **Immediate** in the same settings page, so that parameters follow the window directly.

### 2. The VU meters (optional)

Copy the meter script into your Bitwig scripts folder:

```bash
mkdir -p "$HOME/Bitwig Studio/Controller Scripts/TribandUI"
cp /usr/share/triband-ui/bitwig/TribandUIMeter.control.js "$HOME/Bitwig Studio/Controller Scripts/TribandUI/"
```

Restart Bitwig, then **Add Controller → Triband UI → Triband UI Meter**, and choose **Virtual Raw MIDI/2** as MIDI *output*. The meters show the master track's final level, after everything on the master bus.

### 3. Focus (optional, recommended)

The focus script makes Bitwig follow you. When you turn a knob in a band, Bitwig selects the master track and shows that band's Compressor+ in the device panel, in the mode you are working in (Stereo, Mid or Side). You see the gain reduction, the curve and the meters while you turn.

Copy the script into your Bitwig scripts folder:

```bash
mkdir -p "$HOME/Bitwig Studio/Controller Scripts/TribandFocus"
cp /usr/share/triband-ui/bitwig/TribandFocus.control.js "$HOME/Bitwig Studio/Controller Scripts/TribandFocus/"
```

Restart Bitwig, then **Add Controller → Triband UI → Triband UI Focus**, and choose **Virtual Raw MIDI/2** as MIDI *input*.

Keep the device panel open (press **D** in Bitwig), otherwise there is nothing to show. Focus waits until the knob has been still for a moment before it moves, so it does not jump around while you turn. The crossovers and the global controls (Input, Output, Mix, Mode) do not move the focus.

### 4. The device chain

The repository includes **`bitwig/Triband.bwpreset`** with the complete chain, including the BIG filter and the AIR EQ. Copy it into your Bitwig library, so it shows up in Bitwig's browser:

```bash
mkdir -p "$HOME/Bitwig Studio/Library/Presets/Chain"
cp bitwig/Triband.bwpreset "$HOME/Bitwig Studio/Library/Presets/Chain/"
```

Then drag it from the browser onto your master track. This is what it contains, if you want to build it yourself:

![Triband device chain](docs/chain.svg)

```
Chain                       Wet Gain ← OUTPUT GAIN, Mix ← MIX
└─ Tool                     Gain ← INPUT GAIN
└─ FX Selector              layer ← MODE
   ├─ 1: Multiband FX-3                       (STEREO)
   │     ├─ Low:  Compressor+  (sidechain high-pass ~100 Hz ← BIG)
   │     ├─ Mid:  Compressor+
   │     └─ High: Compressor+ → EQ (high shelf ~10 kHz, +3 dB ← AIR)
   └─ 2: Mid-Side Split
         ├─ Mid:  copy of the Multiband FX-3 above   (MID)
         └─ Side: copy of the Multiband FX-3 above   (SIDE)
```

![The stereo layer, with the High band's Compressor+ and the AIR EQ](docs/chain-stereo.png)
*The stereo layer, with the High band's Compressor+ and the AIR EQ*

![The Mid-Side Split layer](docs/chain-midside.png)
*The Mid-Side Split layer*

### 5. Mapping

Bitwig does not store controller mappings in presets, so you need to map the chain once, even when you use `Triband.bwpreset`. After that, step 6 lets you reuse it without mapping again.

Right-click a parameter in Bitwig, choose **Map to Controller**, then move the matching control in Triband UI. Select the right mode in the window first: STEREO maps to the stereo copy, MID to the Mid copy and SIDE to the Side copy.

A few details:

- **STATUS:** map MUTE to the band's **M** button in Multiband FX-3, and BYPASS to the Compressor+ on/off button. Map MUTE first, click ON, then map BYPASS, so Bitwig learns the right number for each.
- **SOLO** needs no mapping. It works by muting the other bands, using the M buttons you already mapped.
- **Character, GR Mode and VCA Color:** click the button in the window to send a value.

### 6. Using the chain in other projects

Mappings are stored in the Bitwig project, not in presets. Loading `Triband.bwpreset` again gives you the chain *without* your mappings.

To reuse a mapped chain, open the project where you mapped it together with the new project, and drag the whole **Chain** device from one to the other (or copy it with Ctrl+C and paste it with Ctrl+V on the new master track). The mappings come along.

Each project keeps its own chain and its own settings. Triband UI controls the project whose audio engine is active. A good habit is to keep one small project, for example *Triband Template*, that only holds the mapped chain, and drag it from there whenever you need it.

## Using Triband UI

| Action | How |
|---|---|
| Turn a knob | Drag up/down or use the mouse wheel |
| Reset a knob or switch | Right-click |
| Step backwards on Character, GR Mode, VCA Color | Right-click |
| Send all values to Bitwig | **F5** |
| Save | **SAVE** or Ctrl+S |
| Save as | **SAVE AS** or Ctrl+Shift+S |
| Open preset | **OPEN** or Ctrl+O |

Opening a preset only changes the window. Nothing is sent to Bitwig until you press **F5**, so opening a file never overwrites a project by accident.

The exception is program start: when Triband UI starts, it sends the last used preset to Bitwig automatically, so the window and Bitwig agree from the beginning.

Settings and presets are stored in `~/.config/triband-ui/`.

## MIDI implementation

Everything except the global controls follows the mode: STEREO sends on MIDI channel 1, MID on channel 2 and SIDE on channel 3, using the same CC numbers. That includes the per-band controls, the crossovers, BIG and AIR. Only the global controls (Mix, Input Gain, Output Gain and Mode) always use channel 1.

**Per band (Low / Mid / High):**

| Control | CC |
|---|---|
| Threshold | 32 / 25 / 35 |
| Attack | 33 / 27 / 36 |
| Release | 34 / 28 / 37 |
| Gain (band level) | 20 / 21 / 22 |
| Ratio | 40 / 41 / 42 |
| Knee | 43 / 44 / 45 |
| Relax | 46 / 47 / 48 |
| Auto Timing | 49 / 50 / 51 |
| Character | 52 / 53 / 54 |
| GR Mode | 55 / 56 / 57 |
| Mute (127 = muted) | 60 / 62 / 64 |
| Bypass (127 = active, 0 = bypassed) | 61 / 63 / 65 |
| Input (Compressor+ input gain) | 79 / 80 / 81 |
| Make-up | 73 / 74 / 75 |
| VCA Color | 76 / 77 / 78 |

**Crossovers and band switches (follow the mode):**

| Control | CC |
|---|---|
| Low X-over | 23 |
| High X-over | 24 |
| BIG (low band) | 66 |
| AIR (high band) | 67 |

**Global (always channel 1):**

| Control | CC |
|---|---|
| Mix | 29 |
| Input Gain | 30 |
| Output Gain | 31 |
| Mode (0 = Stereo, 64 = Mid, 127 = Side) | 69 |

**Meters (from Bitwig to Triband UI):** channel 16, CC 1 = left, CC 2 = right.

Switches send 0 (off) or 127 (on). Selectors send the middle of each step: Character 10 / 32 / 53 / 74 / 96 / 117, GR Mode 21 / 64 / 106, VCA Color 16 / 48 / 80 / 112.

## Troubleshooting

**Some controls work, others don't, after dragging the chain into a project.**
The project probably has older mappings on the same CC numbers, for example from an earlier version of your chain or another controller script. Remove the old mappings in that project and drag the chain in again.

**Nothing responds at all.**
Check that Triband UI printed `Connected ... to ...` in the terminal, that the Generic MIDI Keyboard controller uses Virtual Raw MIDI/1, and that the project's audio engine is active.

**The VU meters don't move.**
Check that the *Triband UI Meter* controller is added in Bitwig with Virtual Raw MIDI/2 as output, and that Triband UI printed `Meter: connected ...`.

## Known limitations

- **One-way control.** Triband UI cannot read values back from Bitwig. Whatever you change directly in Bitwig is overwritten the next time you press F5 or move that knob in the window.
- Bitwig's own band solo buttons cannot be mapped, so SOLO is done with the mute buttons.
- The meters show the master track level, not the level right after the compressor chain.
- **Focus** selects the master track in Bitwig when it moves, so the track you had selected is deselected.
- **Focus** finds its way by device names and order: the chain on the master track must be called **Chain** or **Triband**, the selector inside it **FX Selector**, and the layers in the FX Selector must be in the order **Stereo**, then **Mid-Side Split**. Inside each band, Compressor+ must be the first device, as in `Triband.bwpreset`.
- Linux only.

## Disclaimer

Bitwig and Bitwig Studio are trademarks of Bitwig GmbH. This project is not affiliated with or endorsed by Bitwig GmbH. The layout is inspired by classic three-band hardware compressors, but Triband UI is an independent project.

## License

MIT. See [LICENSE](LICENSE).
