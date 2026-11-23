# Custom films

A custom film is a variation of a catalog film. It takes everything that comes from the data sheet from an existing film (the **base**): characteristic curves, layer sensitivities, dyes. You can change what a film maker or a lab could do differently: contrast, color separation, grain, halation, print paper, base tint.

A custom film then shows up everywhere:
- **in Anlab** in the film choice (import, redevelop, compare films),
- **on the RX100 III film camera** as a recipe, once Anlab prepares the SD card,
- **when developing** always with the datasheet simulation. spektrafilm does not know custom films.

## Creating a film

1. Open the folder `Pictures/Anlab/Custom films` (create it if it's missing).
2. Put a text file `<id>.json` into it, for example a copy of one of the examples in `labor/filmlabor/eigen/beispiele/`.
3. Anlab reads the folder every time. No restart needed, just reload the page.
4. If a file has an error, it does not appear in the catalog. Anlab shows the reason under the film choice.

On a Mac you can edit the file with TextEdit; first choose *Format → Make Plain Text*. Use a dot for decimals (`1.1`) and straight quotes for text.

The field names are German (Anlab started as a German project). The table explains each one.

## Structure

```json
{
  "id": "portra400-punchy",
  "name": "Portra 400 punchy",
  "kurzname": "Portra punchy",
  "basis": "portra400",
  "iso": 400,
  "beschreibung": "Portra 400 with a bit more contrast and color, printed on Endura Premier.",
  "tipp": "Expose like Portra 400.",
  "film": {
    "kontrast": 1.12,
    "saettigung": 1.3,
    "papier": "endura"
  }
}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Identifier: `a-z`, `0-9`, `-`, `_`, at most 40 characters. Must differ from the built-in films. |
| `name`, `kurzname` | `name` yes | Name and short name shown in Anlab and on the camera |
| `basis` | yes | A film of the datasheet simulation (e.g. `portra400`, `superia400`, `velvia100`) or another custom film |
| `iso` | no | Film speed; otherwise that of the base |
| `beschreibung`, `tipp` | no | Description and tip for the catalog |
| `film` | no | Changes to the simulation (see below) |
| `kamera` | no | Different settings for the RX100 III viewfinder image |

### Changes (`film`)

| Field | Range | Effect |
|---|---|---|
| `kontrast` | 0.5 – 2 | Contrast (gradient) of the negative or slide around mid-gray. 1.1 = 10 % harder. |
| `kontrast_schichten` | each 0.5 – 2 | Contrast per layer `[blue, green, red]`. Unequal values shift the color between shadows and highlights. Example: steeper red, `[1, 1, 1.08]`, gives cool blue-green shadows and warmer highlights. |
| `saettigung` | 0 – 3 | Color separation by the DIR couplers, as a factor on the base (1 = same, 0 = none) |
| `korn` | 10 – 100 | Print Grain Index: 25 barely visible, 37 like Portra 400, 50 clearly visible |
| `lichthof` | each 0 – 1 | Halation around bright lights `[red, green, blue]`; with an anti-halation layer about `[0.03, 0.008, 0]`, like CineStill `[0.3, 0.07, 0]` |
| `lichthof_radius_um` | 10 – 300 | Halation spread in µm on the negative |
| `papier` | list | `endura` (Endura Premier), `portra_endura`, `supra_endura`, `ultra_endura`, `crystal_archive2` (Fuji), `kodak2383` (cinema print film) |
| `grundton` | each −0.2 – 0.2 | Base tint of the print `[warm, green]` as density; Gold has `[0.06, 0]` |
| `lichtart` | `D55` / `3200K` | Light the film is balanced for |

A custom film can use another custom film as its base. The changes are then applied one after the other.

## What doesn't work (yet)

- **No brand-new film from a data sheet.** That needs developer work in `labor/filmlabor/eigen/`.
- **Black-and-white films** use their own development and can't be varied here yet.
