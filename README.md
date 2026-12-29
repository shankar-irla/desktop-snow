<p align="center"><img src="assets/banner.svg" alt="Spark24 — atmospheric weather, right on your desktop" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/macOS-supported-111827?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Python-PySide6-3776AB?logo=python&logoColor=white" alt="Python and PySide6">
  <img src="https://img.shields.io/badge/Privacy-local%20settings-7C9DC5" alt="Local settings">
</p>

## Weather that belongs on your desktop

Spark24 adds a quiet, interactive weather layer to your Windows or Mac desktop. Snow settles on window edges, leaves and petals drift past, and rain traces the tops of your windows. The overlay stays click-through until you reach a drift or snowball.

Choose one weather mode or blend two. Tune intensity, wind and opacity, then let the scene run in the background while you work.

## See it in action

<p align="center"><img src="assets/desktop-preview.jpg" alt="A snowy desktop with drifting flakes and tiny snowmen" width="100%"></p>
<p align="center"><sub>Spark24 running over a winter desktop.</sub></p>

<p align="center"><img src="assets/demo.gif" alt="Snow settling on windows and parting under the cursor" width="100%"></p>
<p align="center"><sub>Snow settles on window edges, then parts and sprays when you sweep through it.</sub></p>

## Four ways to change the atmosphere

<p align="center"><img src="assets/weather-modes.svg" alt="Snow, autumn leaves, rain, and cherry blossom weather modes" width="100%"></p>

- **Snow:** soft flakes, window-edge drifts, rolling snowballs and little snowmen.
- **Autumn leaves:** warm leaves tumble and gather in light drifts.
- **Rain:** slanted rain and delicate trails that run down window edges.
- **Cherry blossom:** pink petals drift, fade and gather softly.
- **Blend two modes:** make a snowfall with blossom, rain with leaves, or any other pairing.

## Tune the details

<p align="center"><img src="assets/preferences-preview.png" alt="Weather preferences for intensity, wind, opacity, interaction, melting and privacy" width="460"></p>

- Adjust **intensity**, **wind** and **opacity** from Preferences or use a quick mood preset.
- Enable gentle melt so drifts recede over time.
- Keep cursor play on, or make the overlay passive.
- Pause when a full-screen app is active.
- Hide effects from screenshots and screen sharing by default. Turn the setting off to include them.
- Control weather from the system tray or menu bar. Settings stay on this device.

## Snowman controls

The floating snowman stays available when weather is off:

- **Click once** to turn weather on or off.
- **Double-click** to open Preferences. The first click is held briefly so it does not toggle weather before Preferences opens.
- **Drag** the snowman to move it. Its position is saved relative to that display and restored on the next launch.
- **Hold for 1.5 seconds** to see the progress ring and choose whether to close the app.
- Choose **Restore snowman position** in the system tray menu to return it to the default corner.

A one-time first-launch tip explains these controls.

## A peek under the snow

Each particle has its own pace and phase. Surface checks let the weather settle on window edges while the overlay remains transparent everywhere else.

Spark24 removes pile data for window handles that are no longer present, restores the normal cursor after leaving an interactive drift, and only changes the operating-system click-through setting when interaction state changes.

<p align="center"><img src="assets/code-highlight.svg" alt="Code view of the surface collision check in desktop_snow.py" width="100%"></p>

```python
def surface_at(self, x, old_y, new_y, use_pile=True):
    for surface in self.surfaces:
        key, pile, left, top, segs = surface
        if not any(a <= x <= b for a, b in segs):
            continue
        index = min(max(int((x - left) // STEP), 0), len(pile) - 1)
        edge = top - pile[index] if use_pile else top
        if old_y <= edge <= new_y:
            return surface
```

The full particle simulation lives in [`desktop_snow.py`](desktop_snow.py#L143).

## Run from source

```bash
pip install -r requirements.txt
python desktop_snow.py
```

Run the snowman interaction regression checks with:

```bash
python -B -m unittest -v test_toggle
```

These checks exercise Qt interaction events. They do not verify native overlay click-through or multi-monitor behavior on every operating system.

Stage 2 also received focused offscreen checks for rain travel at 30 and 60 simulation steps per second, closed-window pile cleanup, cursor transitions, and click-through state changes. These focused checks are not part of the snowman test command above.

Use the **[Actions](https://github.com/shankar-irla/desktop-snow/actions)** tab to download the latest build artifact.

- **Windows:** extract the artifact and run `DesktopSnow.exe`.
- **macOS:** extract `DesktopSnow-mac.zip`, then open `DesktopSnow.app`. The app is unsigned; if macOS blocks it, use **System Settings → Privacy & Security → Open Anyway**.

The current workflow still uses the legacy `DesktopSnow` artifact names; installer and release naming will be updated during the packaging stages.


## Project notes

Spark24 is an independent project. It does not collect data, use accounts or make network requests. It is inspired by the small seasonal details that make a desktop feel alive and is not affiliated with any other desktop weather app.

<p align="center">
  <b>Designed &amp; developed by I G Siva Shankar and Vivek Chittibothula</b><br>
  <a href="https://shankar-irla.vercel.app/">Portfolio</a> · <a href="https://github.com/shankar-irla">GitHub</a>
</p>
