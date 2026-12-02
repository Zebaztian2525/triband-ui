# Triband UI – User Manual

Triband UI is a three-band compressor that you play like a piece of studio hardware. The window itself makes no sound: every knob sends MIDI to a chain of Bitwig devices, where three **Compressor+** devices do the work, one per frequency band. This manual explains what each control does, and how to use the whole thing on a mix.

For installation and Bitwig setup, see [README.md](README.md).

---

## 1. How the sound travels

```
Input Gain → split into Low / Mid / High → one Compressor+ per band → bands summed → Mix (wet/dry) → Output Gain
```

- The **crossovers** decide where Low ends and Mid begins, and where Mid ends and High begins.
- Each band is compressed on its own. A loud kick drum makes the Low band compress, but it does not pull down the cymbals in the High band. That is the main reason to use a multiband compressor on a mix: dynamics control that is much less audible than with a single full-range compressor.
- In **MID** and **SIDE** mode the signal is first split into its mid part (what is the same in left and right: usually vocals, kick, bass, snare) and its side part (what differs between left and right: stereo guitars, keys, reverb, room). Each part then gets its own three-band compressor.

---

## 2. The window, section by section

### Input

| Control | What it does |
|---|---|
| **GAIN** | Level into the whole chain. More input means more compression at the same thresholds, and it also drives the VCA Color modes harder, which makes their character more obvious. |

### Mode

| Position | What happens |
|---|---|
| **STEREO** | Normal processing of left and right. |
| **MID** | Mid/side processing. The bands you see now control the mid part. |
| **SIDE** | Mid/side processing. The bands you see now control the side part. |

STEREO, MID and SIDE each keep their **own complete set of settings**. Switching mode never overwrites anything: you can go back and forth freely. MID and SIDE together form one mid/side setup, so both are active as soon as either is selected.

The first time you switch to a mode, it starts as a copy of the mode you came from, so you have a sensible starting point. The copy is only made in the window: press **F5** to send it to Bitwig, or move the controls you want to change.

### Preset bar and VU meters

| Control | What it does |
|---|---|
| **OPEN** | Loads a preset into the window. Nothing is sent to Bitwig until you press **F5**. |
| **SAVE** | Saves the current preset (Ctrl+S). If no preset file is open yet (the title shows *Default*), it works like SAVE AS. Changes are also saved automatically a moment after you make them. |
| **SAVE AS** | Saves under a new name (Ctrl+Shift+S). A good habit is one preset per song. |
| **VU meters** | Show the master track's output level, left and right, with classic slow VU movement. They show the level after everything on the master bus, including a limiter if you have one. |

### Output

| Control | What it does |
|---|---|
| **MIX** | Blend between the dry signal and the compressed signal. 100 % is fully compressed. Lower values give parallel compression: the density of the compressed sound with the life of the original. |
| **GAIN** | Overall output level. Use it to match the loudness with the chain bypassed, so you judge the sound and not the volume. |

### Crossovers

| Control | What it does |
|---|---|
| **LOW X-OVER** | Where the Low band ends and the Mid band begins. |
| **HIGH X-OVER** | Where the Mid band ends and the High band begins. |

The crossovers follow the mode, so MID and SIDE can have different split points than STEREO. Set them **first**, before anything else (see 3.1), because moving them changes what every band hears.

### The three bands

Each band has the same main controls.

| Control | What it does |
|---|---|
| **THRESHOLD** | The level where compression starts. Lower threshold = more of the signal is compressed. |
| **SOLO** | Listen to this band only. Works across MID and SIDE too: soloing a band in MID silences the whole SIDE part. |
| **STATUS** | **MUTE** silences the band. **ON** is normal. **BYP** bypasses the compressor: the band still plays, just uncompressed. |
| **VCA COLOR** | The tone the compressor adds when it works: **Clear** (no colour), **Prism** (a blend of single-band and multiband behaviour), **Transistor** (a steady analog feel, slightly fuller lows and softer highs when compressing), **Saturate** (a moving, tape-like feel with a midrange lift when compressing). |
| **INPUT** | Gain into this band's compressor, ±24 dB. Centre = 0 dB. More input means more compression at the same threshold, and it drives the VCA COLOR harder. |
| **MAKE-UP** | Gain after the compressor, to win back the level that compression took away. Centre = 0 dB. |
| **ATTACK** | How fast the compressor grabs a signal that goes over the threshold. Slow attack lets transients (the snap of drums, picking, consonants) through. |
| **RELEASE** | How fast it lets go when the signal falls below the threshold. Very fast release can make the sound pump or distort; slow release sounds smoother. |
| **GAIN** | Band level after compression. The three GAIN knobs together act like a broad three-band EQ. |
| **RATIO** | How hard the compressor pushes down. 2:1 is gentle, 10:1 and higher is heavy. |
| **KNEE** | Shapes the curve just below the threshold, from a hard to a soft transition into compression. |
| **RELAX** | Bends the curve back toward no compression, starting with the loudest signals. Useful when the loudest peaks are being squashed too hard. |
| **AUTO** | Auto Timing: how much Attack and Release adapt automatically to the music and the chosen Character. |
| **CHARACTER** | The compressor's timing style: **Vanilla** (settings applied as they are), **Smooth** (slow and gentle, very little distortion), **Over** (fast, for obvious heavy compression), **Glue** (slow attack and quick release, keeps transients), **Resist** (longer envelopes with quick recovery, keeps the low end, can add warmth), **Smash** (quick attack and release, aggressive). |
| **GR MODE** | **Standard** is ordinary downward compression. **Beyond** extends the range for both upward and downward compression. **Dual** combines upward and downward compression, which can lift quiet parts while controlling loud ones. |

Band-specific switches:

| Control | What it does |
|---|---|
| **BIG** (Low band) | Makes the Low band's compressor less sensitive to deep bass. The bass is still there, but it triggers less compression, so the low end stays thick and warm while it is still kept in check. |
| **AIR** (High band) | A gentle lift of the very top after compression, to bring back openness that heavy compression can take away. |

---

## 3. Working with Triband

### 3.1 Set the crossovers first

1. Press **SOLO** on the Low band.
2. Turn **LOW X-OVER** until the Low band contains what you want it to control, for example kick and bass but not the body of the snare.
3. Solo the High band and set **HIGH X-OVER** the same way, for example cymbals, air and sibilance, but not the guitars' body.
4. Solo off.

If a band seems to do nothing, or the High band sounds dull whatever you do, check the crossovers first. A HIGH X-OVER set very high leaves almost nothing in the High band.

### 3.2 Level-match with MAKE-UP, then balance with GAIN

Louder almost always sounds better to the ear, which makes it easy to fool yourself. Give MAKE-UP and GAIN separate jobs:

- **MAKE-UP** repairs the level that compression removed.
- **GAIN** shapes the balance between the bands.

For each band:

1. Press **SOLO**.
2. Switch **STATUS** between ON and BYP.
3. Adjust **MAKE-UP** until the band sounds equally loud in both positions.

Now BYP tells you honestly what the compression does to the sound. When all three bands are matched, turn solo off and shape the overall balance with the three **GAIN** knobs.

Do the matching with MIX at 100 %, and blend afterwards.

### 3.3 Listen, compare, check

- Compare with the whole chain switched off in Bitwig, at the same loudness (use OUTPUT GAIN).
- Check on more than one system: monitors, headphones, small speakers. Small earbuds have very little deep bass, so don't set the Low band only on them.
- In Bitwig you can see how much each Compressor+ is reducing. For gentle bus work, a couple of dB is often enough.

### 3.4 Seeing what you hear

With the **Focus** script installed (see README), Bitwig shows the Compressor+ of the band you are turning, with its gain reduction, curve and meters. Use it while you learn: watch how much each band compresses, how Attack and Release change the movement, and what Ratio, Knee and Relax do to the curve.

Then look away from the screen. Switch **STATUS** between ON and BYP and decide with your ears. The numbers help you understand what is happening, but the mix is judged by listening.

---

## 4. Choosing Character, VCA Color and GR Mode

These three selectors shape *how* each band compresses. The suggestions below are starting points, based on what each mode is designed to do. They are not rules: step through the options while the music plays and keep what sounds right.

A general tip: colour works best in moderation. Use a coloured VCA mode (Transistor or Saturate) on one or two bands rather than all three, and compare with Clear now and then.

To hear more of a band's colour, turn up that band's **INPUT**. The compressor is then driven harder, so the VCA COLOR becomes more obvious. Turn **MAKE-UP** down by the same amount, so the band does not simply get louder: you then hear the colour, not the extra level. Because INPUT also pushes the signal further over the threshold, you may want to raise the THRESHOLD a little if the band starts to compress more than you want.

### Low band

Bass notes have long waveforms, and very fast compression can distort them or make the low end flutter.

| Selector | Good first choices | Why |
|---|---|---|
| **CHARACTER** | **Resist**, **Smooth** | Resist keeps the low end solid and recovers quickly. Smooth is gentle with little distortion. |
| | *Careful with* Smash, Over | Their fast timing can distort deep bass. Use them as an effect. |
| **VCA COLOR** | **Clear**, **Transistor** | Clear for transparent control. Transistor adds a little weight in the lows when it compresses. |
| | **Saturate** | For extra warmth, if the bass sounds thin or sterile. |
| **GR MODE** | **Standard** | Plain downward compression for a steady low end. |
| | **Dual** | Can lift quiet bass notes while holding the loud ones, useful in sparse arrangements. |
| | *Careful with* Beyond | Upward compression also lifts rumble and low noise. |

### Mid band

Most of the music lives here: vocals, guitars, keys and the body of the snare. Changes are very audible.

| Selector | Good first choices | Why |
|---|---|---|
| **CHARACTER** | **Vanilla**, **Glue** | Vanilla is predictable and does what the knobs say. Glue keeps transients and sounds natural. |
| | **Over** | For an upfront, obviously compressed, aggressive sound. |
| **VCA COLOR** | **Prism** | A smooth blend that often suits vocals and busy midrange. |
| | **Saturate** | Adds midrange presence and movement. Nice when a vocal or guitar needs to cut through. |
| | **Clear** | When the midrange should stay exactly as it is. |
| **GR MODE** | **Standard** | Control of the loud parts. |
| | **Dual** | Brings up quiet details (breaths, picking, room) while keeping the peaks in check. |

### High band

Cymbals, air, sibilance and the attack of many instruments. Too much compression here quickly makes a mix dull.

| Selector | Good first choices | Why |
|---|---|---|
| **CHARACTER** | **Glue** | Keeps the snap of hi-hats and consonants. |
| | **Smooth** | Calms a splashy cymbal wash without sounding compressed. |
| | **Vanilla** with fast attack | To catch harsh peaks and sibilance precisely. |
| **VCA COLOR** | **Clear** | The safest choice for the top end. |
| | **Prism** | When Clear sounds too clinical. |
| | *Careful with* Transistor | It softens the highs when compressing. Good for harsh material, but can make a mix dull. |
| | *Careful with* Saturate | Can add sheen, but also harshness. |
| **GR MODE** | **Standard** | For controlling peaks. |
| | *Careful with* Beyond, Dual | Upward compression lifts hiss, sibilance and reverb tails along with the air. |

### MID and SIDE

In mid/side mode, the two parts of the stereo image do different jobs, and they usually want different treatment.

**MID: the centre** (vocal, kick, bass, snare)

- This is where firm control pays off. The centre carries the song.
- **Low band:** Resist with **BIG** on, for a steady and full foundation.
- **Mid band:** Glue or Vanilla with **Prism**, to keep the vocal forward and stable. Try **Saturate** if the vocal needs more presence.
- **High band:** **Clear**, with enough compression to catch sibilance, but no more.

**SIDE: the width** (stereo guitars, keys, reverb, room)

- Use lighter compression here: higher thresholds, gentle ratios, and **Smooth** or **Vanilla**, with **Clear** as VCA mode.
- **Avoid pumping on the sides.** When the side part pumps, the whole stereo image breathes in and out, which is very distracting. Slower release and Glue help.
- **Low band:** there is usually very little bass in the sides, because bass is normally mono. Keep this band gentle or on BYP. Heavy compression here can make the low end unstable in stereo.
- **High band:** **Dual** or **Beyond** can lift ambience and air in the sides, which makes the mix feel wider. Go carefully, because it also lifts noise and reverb tails.
- Check the result in mono from time to time. If the mix changes a lot, the side processing is probably too strong.

---

## 5. Recipes

These are starting points, not finished settings. Every mix is different, so let your ears decide.

### Gentle glue on the master bus

- Character **Glue** or **Vanilla**, VCA **Clear** or **Prism**.
- Low ratio, threshold just high enough that only the louder parts are touched.
- Medium-slow attack, so transients survive; medium release, a little Auto Timing.
- **MIX** well below 100 % if the compression starts to pump. Subtle parallel compression keeps the energy while the mix stays smooth.
- **BIG** on, if the low end feels squeezed.

### A tight, solid low end

- Compress the **Low band** harder: lower threshold, higher ratio, faster attack.
- Keep Mid and High light, or set them to BYP.
- Character **Resist** keeps the bass solid; **BIG** keeps it full.

### Taming a boomy or resonant range

1. Choose the band where the problem lives, and **SOLO** it.
2. Move the crossovers until the band contains mostly the problem frequencies.
3. Lower the threshold until it compresses only when the boom jumps out.
4. Solo off. The range is now controlled only when it gets too loud, which an EQ cannot do.

### Harsh or too dull top

- **Harsh:** lower the High band threshold, quicker attack, so sibilance and cymbal peaks are caught.
- **Dull after compression:** longer attack, higher threshold, Character **Glue**, VCA **Clear**, and **AIR** on.

### Bringing a vocal forward in a finished mix (MID mode)

A lead vocal usually sits in the middle, so it lives in the mid part, while stereo guitars and keys live mostly in the side part.

1. Switch to **MID**.
2. Set the crossovers so the Mid band covers the main range of the voice.
3. Raise that band's **GAIN** a little.

The vocal comes forward while the stereo instruments in the same frequency range are left mostly alone.

### Widening the mix (MID mode)

- In **MID**, lower the High band's **GAIN** slightly, and leave Low and Mid as they are. The sides then sound relatively wider at the top.
- Go carefully. Too much creates a hole in the middle, and the mix loses its centre.

### Parallel compression

- Compress harder than you normally would, then bring **MIX** down until the density sits under the original dynamics.
- Particularly nice on drums, bass and full mixes that sound lifeless when compressed normally.

### Exploring Character and VCA Color

- Loop a short section and step through **CHARACTER** (left-click forward, right-click back) on one band at a time.
- Do the same with **VCA COLOR**. Raising **INPUT GAIN** makes the colour more audible; turn OUTPUT GAIN down to compensate.

---

## 6. Everyday tips

- **One preset per song.** Use SAVE AS with the song's name, and OPEN it when you come back.
- **F5 sends everything.** After opening a preset, or after starting Bitwig, press F5 to push all values to Bitwig. Remember that F5 overwrites whatever is set in Bitwig.
- **When the program starts** it sends the last preset to Bitwig automatically.
- **Right-click** resets knobs and switches, and steps backwards on Character, GR Mode and VCA Color.
- **Takeover mode** in Bitwig: *Immediate* makes Bitwig follow the window directly.
- **Keep a template project** with the mapped chain, and drag the chain from it into new songs.

## 7. Keyboard and mouse

| Action | How |
|---|---|
| Turn a knob | Drag up/down, or mouse wheel |
| Reset a knob or switch | Right-click |
| Next / previous Character, GR Mode, VCA Color | Left-click / right-click |
| Send all values to Bitwig | F5 |
| Save | Ctrl+S |
| Save as | Ctrl+Shift+S |
| Open preset | Ctrl+O |

---

If something does not respond, see *Troubleshooting* in [README.md](README.md).
