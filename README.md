# ASCII Generator

Turns images and videos into ASCII art.

<img src="assets/demo.webp" width="100%" alt="Anime scene as animated ASCII art">

<sub>The scenes belong to their owners. Flashing lights.</sub>

## In the browser

Download `index.html` and open it. Drop an image in, play with the sliders, save it as text or SVG. Your image never leaves your computer.

## In the terminal

Needs Python 3. Videos also need [ffmpeg](https://ffmpeg.org).

```bash
pip install -r requirements.txt
python image.py photo.jpg result --width 100
python video.py clip.mp4 result.webp --start 2 --end 6 --width 130
```

`image.py` writes `result.txt` and `result.svg`. `video.py` writes an animated WebP without sound.

Run either one with `--help` for all options.
