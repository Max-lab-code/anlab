# Changelog

## Camera app

The film camera app for the Sony RX100 III. Anlab shows these notes next to each version under “Camera app”.

### 0.4.2 (2026-12-01)
- **English interface:** the app speaks English or German. By default it follows the camera's system language: German if the camera is set to German, otherwise English.
- To choose the language yourself, put a file `FILMCAM/LANGUAGE.TXT` on the card with `en` or `de` (`auto` = system language).
- Creative Styles, white balance and exposure modes use the same names as the camera's English menu.
- The built-in films come with English descriptions.

### 0.4.1 (2026-11-04)
- **Light meter:** the needle now really meters, in M mode too. It is based on 344 readings from the camera: 1/256 stop per unit.
- In A, S and P the needle shows the exposure compensation. If the camera hits a limit (e.g. f/2.8 at the long end), it shows the real over- or underexposure.
- A triangle on the scale marks the film's target value (Portra +0.7). Green means the exposure suits this film.

### 0.4.0 (2026-11-03)
- **Change film at any time:** `MENU` → Change film. A started roll keeps its frame counter and continues later at the same frame. It stays taken out of the bag, so there are no extra frames.
- Film selection and history show started rolls (“STARTED”).
