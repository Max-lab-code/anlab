# Anlab

**A film lab on your Mac.** Anlab develops your digital RAW files the way a lab develops film: with the color, grain and halation of real film stocks.

*film modeling powered by [spektrafilm](https://github.com/andreavolpato/spektrafilm)*

© 2026 Max-lab-code · GPLv3

---

## What it does

- **Develop RAWs as film:** pick a film stock, and Anlab runs your RAWs through a physical model of film and print paper. It includes color negative, slide and black-and-white film.
- **Two film engines:**
  - **spektrafilm** by Andrea Volpato, a spectral simulation of film and paper.
  - **Anlab's own simulation**, built from manufacturer data sheets and general physics.
- **Photo envelope:** a newly developed roll arrives sealed. Open it and look through the prints one by one, like picking up film from the lab.
- **Compare films:** see the same negative as a different film stock.
- **Sort and export:** stars, flags, cropping and zoom. Export to Apple Photos or a folder.
- **Sony RX100 III film camera (optional):** a companion camera app turns the RX100 III into a "film camera" with a film bag, 36 exposures and no preview. Anlab packs the film bag onto the SD card, develops the rolls and installs the camera app.

Anlab runs locally on your Mac (only at `127.0.0.1`). Your photos never leave your computer.

## Requirements

- A Mac with Apple silicon
- About 4 GB of free space for the setup

## Setup

```sh
sh scripts/setup.sh
```

This downloads everything into the folder `tools/` inside Anlab: Python 3.13 via [uv](https://github.com/astral-sh/uv), spektrafilm and its dependencies, and Sony-PMCA-RE for the camera app. Nothing outside the Anlab folder is changed.

## Start and stop

Double-click **Anlab.app** in the Anlab folder (setup builds it). Anlab opens in your browser.

From the Terminal:

```sh
sh scripts/anlab.sh
```

```sh
sh scripts/anlab.sh stop
```

## How to use it

1. **Import RAWs:** choose a memory card or a folder with RAW files. Each import becomes a roll.
2. **Pick a film:** every film comes with a short note on what it's good for (light, subjects, tips).
3. **Open the envelope:** the roll comes back sealed. Flip through the prints, give stars, keep or reject.
4. **Compare films:** press `V` to see the same negative as other films, side by side or with a slider.
5. **Export:** to Apple Photos (one album per roll) or as copies into a folder.

Two film engines are available: **spektrafilm** (default) and the **datasheet simulation**, which is built from manufacturer data sheets. You can switch per roll with “Redevelop”.

The interface is in English; the switch at the bottom left changes it to German.

## Where your files are

| What | Where |
|---|---|
| Developed rolls (prints, negatives, notes) | `~/Pictures/Anlab` |
| Copies from “Copy to a folder” | `~/Pictures/Anlab/Selects` |
| Custom films | `~/Pictures/Anlab/Custom films` ([docs/CUSTOM_FILMS.md](docs/CUSTOM_FILMS.md)) |
| Caches (can be deleted) | `~/Library/Caches/Anlab` |
| Log | `~/Library/Logs/Anlab.log` |

Your original RAW files are copied into the roll and never changed.

## Installing the camera app (Sony RX100 III only)

> **Warning:** Installing apps on a Sony camera is not supported by Sony. You do this **at your own risk**. Anlab only works with the **RX100 III**.

- Anlab uses [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) with exactly two commands: `info` (read the camera model) and `install` (install the app).
- It never touches the firmware or service functions, and it never updates the firmware.
- The app is installed the same way as Sony's own PlayMemories Camera Apps.

## Credits and licenses

- **Anlab:** © 2026 Max-lab-code, licensed under the [GNU General Public License v3](LICENSE).
- **[spektrafilm](https://github.com/andreavolpato/spektrafilm)** by Andrea Volpato: GPLv3. Its film profiles are CC BY-SA 4.0. Anlab downloads spektrafilm during setup and does not include its code, profiles or LUTs.
- **[Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE)** by ma1co: MIT license. Downloaded during setup from the official release.
- **Barlow Condensed** font: SIL Open Font License 1.1 (`app/src/main/assets/fonts/OFL.txt`).

Anlab is not affiliated with Sony, Kodak, Fujifilm, Ilford or any other manufacturer. Film and camera names are trademarks of their owners and are used only to describe which film a simulation is modeled on.
