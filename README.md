# Anlab

**Turn a digital camera back into a film camera.**

Anlab started with one wish: to take pictures again the way it felt with film. No screen to check after every shot, no endless retakes, just a roll with 36 exposures and the surprise when the prints come back from the lab.

Anlab does this in two parts that work together:

- **On the camera:** a companion app turns the **Sony RX100 III** into a "film camera". You load a film from your film bag, you have 36 exposures, there is no image review, and at the end you rewind. You just shoot, undisturbed.
- **On your Mac:** Anlab is the lab. It packs the film bag onto the SD card, develops the exposed rolls like real film and hands them back in a sealed photo envelope.

Along the way you can try many different film stocks, and in the **lab workbench** you can follow every step of the process, from exposure to the negative, the enlarger, the print and the scan.

No RX100 III? Anlab also develops RAW files from other cameras, so you can use the lab on its own.

*film modeling powered by [spektrafilm](https://github.com/andreavolpato/spektrafilm)*

© 2026 Max-lab-code · GPLv3

If you enjoy Anlab, you can support it on [Ko-fi](https://ko-fi.com/maxlabcode) ☕

---

## The analog workflow

1. **Pack your film bag:** choose films from the catalog (Portra, Gold, Ektar, Velvia, CineStill and more). Anlab writes them to the SD card.
2. **Shoot:** in the camera app you pick a film from the bag and take up to 36 pictures. There is no image review. A light meter needle helps you expose for the film. You can change rolls at any time and finish them later.
3. **Bring the roll to the lab:** put the SD card into your Mac. Anlab develops each roll as the film you shot it on.
4. **Open the envelope:** the roll comes back sealed. Open it and flip through the prints one by one, like picking up film from the lab.

## What the lab does

- **Develops RAWs as film:** Anlab runs your RAWs through a physical model of film and print paper: the colors, grain and halation of real film stocks. It covers color negative, slide and black-and-white film.
- **Two film engines:**
  - **spektrafilm** by Andrea Volpato, a spectral simulation of film and paper.
  - **Anlab's own datasheet simulation**, built from manufacturer data sheets and general physics.
- **Lab workbench:** take one frame through the whole process step by step: the scene, the latent image in the three layers, the dyes after development, the negative on the light table, the enlarger, the print and the scan. At each station you have the controls a real lab has: exposure, push/pull development, color separation, grain, halation, filter head, print exposure and photo paper. Characteristic curves and spectral charts show what happens behind it.
- **Compare films:** see the same negative as a different film stock, side by side or with a slider.
- **Sort and export:** stars, flags, cropping and zoom. Export to Apple Photos or to a folder.
- **Camera app installation:** install and update the RX100 III camera app directly from Anlab.

Anlab runs locally on your Mac (only at `127.0.0.1`). Your photos never leave your computer.

## Requirements

- A Mac with Apple silicon or Intel (tested on Apple silicon)
- About 4 GB of free space for the setup

## Download

1. On this page, click the green **Code** button, then **Download ZIP**. You don't need a GitHub account.
2. Double-click the ZIP in your Downloads folder to unpack it.
3. Move the unpacked folder to where it should stay, for example your home folder. Do this before the setup: if you move it later, run the setup again.

## Setup

You do this once. It needs an internet connection and takes a few minutes.

1. Open **Terminal** (Applications → Utilities, or search for it with ⌘ Space).
2. Type `cd ` (with a space after it), drag the Anlab folder from the Finder into the Terminal window and press Return.
3. Type this and press Return:

```sh
sh scripts/setup.sh
```

The setup downloads everything into the folder `tools/` inside Anlab: Python 3.13 via [uv](https://github.com/astral-sh/uv), spektrafilm and its dependencies, and Sony-PMCA-RE for the camera app. Nothing outside the Anlab folder is changed.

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

1. **Import RAWs:** choose a memory card or a folder with RAW files (ARW, DNG, CR2, CR3, NEF, RAF, ORF, RW2, PEF, SRW). Each import becomes a roll; more frames than a roll holds are split into several rolls. Files that are only in iCloud are downloaded when needed.
2. **Pick a film:** browse the whole catalog with filters for film type, light and subject. Every film comes with notes on what it's good for, and Anlab suggests films that suit the light in your photos.
3. **Open the envelope:** the roll comes back sealed. Flip through the prints, give stars, keep or reject.
4. **Compare films:** press `V` to see the same negative as other films, side by side or with a slider.
5. **Lab workbench:** open a frame in the workbench (sidebar, or from the loupe) to follow it from exposure to scan and adjust it like in a darkroom.
6. **Export:** to Apple Photos (one album per roll) or as copies into a folder.

With the RX100 III: use **Pack film bag** before you go out and **Develop SD card** when you come back.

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
