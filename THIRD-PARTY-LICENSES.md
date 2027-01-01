# Third-party software

## Python (the skill and the command line)
| Package | License | Use |
|---|---|---|
| Pillow | MIT-CMU (HPND) | Drawing frames |
| NumPy | BSD-3-Clause | Arrays, gradients |
| pandas | BSD-3-Clause | Reading the export |
| openpyxl | MIT | `.xlsx` engine for pandas |
| ffmpeg-python | Apache-2.0 | Driving ffmpeg |
| imageio-ffmpeg (optional) | BSD-2-Clause | Supplies an ffmpeg binary when none is installed |
| FFmpeg (binary, not bundled) | LGPL-2.1+ or GPL, depending on the build | Video encoding |

## Web studio (loaded from CDNs, not bundled)
| Library | License | Use |
|---|---|---|
| SheetJS Community Edition 0.20.3 | Apache-2.0 | Reading `.xlsx` / `.csv` in the browser |
| mp4-muxer 5.1.3 | MIT | Packing encoded frames into an MP4 (loaded only when you export) |

## Fonts
The web studio loads **Sora** and **DM Sans** from Google Fonts (SIL Open Font License 1.1). The Python renderer uses fonts already on the machine (Noto Sans, DejaVu Sans or Arial). No fonts are bundled.
