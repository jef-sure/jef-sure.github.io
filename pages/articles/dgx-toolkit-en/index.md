---
description: "Building DGX, an ESP32 graphics library: glyph morphing, the flash cache, translucency, stray pixels on QSPI, JPEG, and 60 frames a second."
---

# DGX: an ESP32 graphics toolkit, I2C to MIPI-DSI

*First published on [Hackaday.io](https://hackaday.io/project/207658-dgx-an-esp32-graphics-toolkit-i2c-to-mipi-dsi) as a project of logs, which goes on; this page has the first nine.*

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/qjbTV1M1wvY" title="YouTube" allowfullscreen></iframe></div>

Most of the work went into problems outside the drawing code: the same code taking twice as long in one build as in another because of where the linker put it, a QSPI panel drawing stray pixels, a frame buffer in PSRAM read by the display while the processor is still writing it. The logs take these one at a time, with the numbers measured on the boards.

The handwritten fonts and the morphing DGX started with are described in a separate project, Bringing Text to Life on an ESP32: [Bringing Text to Life on an ESP32](../living-water-en/index.md)

The picture is drawn by DGX itself: the dot morph with glow and the handwritten font with a soft pen, the library's own code built for a PC instead of an ESP32.

**What DGX has today:**

- Drivers for ILI9341, ST7735, ST7789, ST7796S, GC9A01, NV3041A, NV3007, ST77916, AXS15231B, CO5300 (AMOLED), JD9165, JD9365, ST7701S, SSD1351, SSD1306, SSD1309, SH1106, ST7565R, ST7920, SSD1322 and SSD1680 (black/white/red e-paper), and parallel RGB panels set up by their timing.
- SPI, QSPI, I2C, 8-bit parallel, parallel RGB and MIPI-DSI buses.
- Virtual screens in RAM at 1 to 32 bits a pixel; an 8-bit screen goes to the display through a color table; a translucent overlay layer over a screen.
- Lines, circles, ellipses, arcs, polygons and textured quads with hard or soft edges; UTF-8 text in eight orientations, anti-aliased if needed.
- A JPEG decoder (a reworked TJpgDec), and PNG, JPEG and SVG files converted to pictures at build time.
- Dot-matrix morphing and handwritten fonts made of Bézier curves.
- It has run on an ESP32 (the CYD), an ESP32-C3, several ESP32-S3 boards and three ESP32-P4 boards; for the other chips it is checked by builds in CI.

The code, the documentation and the examples are on GitHub: [DGX](https://github.com/jef-sure/esp32-component-dgx)

An ESP-IDF project gets it from the [component registry](https://components.espressif.com/components/jef-sure/dgx), with

```
idf.py add-dependency "jef-sure/dgx"
```

The logs, in the order to read them:

1. [Glyph morphing: where the orphans go](#log-253885)
2. [The flash cache: same code, twice the time](#log-253951)
3. [Translucency on a display that is never read](#log-253997)
4. [Slower than a pixel a frame](#log-254085)
5. [The display in a window on a PC](#log-254109)
6. [A pair of pixels outside the window](#log-254155)
7. [The same test beside LovyanGFX](#log-254156)
8. [JPEG on the ESP32-S3: from 44 ms to 10](#log-254215)
9. [Sixty frames a second, until Wi-Fi starts](#log-254460)

## Glyph morphing: where the orphans go {#log-253885}

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/3ullNSnS7bI" title="YouTube" allowfullscreen></iframe></div>

DGX's dot morph takes two matrices of cells, the symbol on the screen and the next one, and moves dots between them along straight lines, with glow and phosphor persistence. How the source of each new dot is chosen and how a frame is drawn is covered in the "Dot morphing" log of the text project: [Dot morphing](../living-water-en/index.md#log-252087)

That log mentions in passing that the leftover dots can leave by merging into the dots that stay. This one shows how the target of each is chosen and what it costs.

Each cell falls into one of four cases: off in both symbols, on in both, on only in the new one, on only in the old one. In the third case a dot has to come from somewhere, and finding its source is most of the work. The fourth case is simple by default: an old dot that no new dot took as its source fades in place. The earlier log calls these the leftover dots; the code, and the rest of this log, call such a dot an orphan.

With letters this looks wrong. In E → F the stem and the top and middle bars stay, and the bottom bar fades in place, as if erased.

**Orphans that flow**

With DGX_MORPH_ORPHANS_MERGE an orphan flies into the nearest dot that stays on the screen, static or arriving, and disappears into it. Any number of orphans can flow into the same dot.

```
dgx_morph_options_t options = { DGX_MORPH_ORPHANS_MERGE, 8 };
dgx_morph_t *morph = dgx_morph_create_with(from, to, dgx_morph_sources_cells, NULL, &options); 
```

**The target is found in three steps; an orphan takes it from the first step that finds one.**

1. Along the figure. An orphan with a dot of the new symbol among its eight neighbours takes that dot. The other orphans take the target of a neighbouring orphan, wave after wave, cell by cell along the figure.
2. By rings. An orphan the wave did not reach, such as a separate piece that disappears as a whole, gets the nearest dot of the new symbol, searched ring by ring around it.
3. The rest fades in place, as before.

![](3041931796848414787.png)

The first step is there because of the E. By distance alone, the right half of its bottom bar is nearer to the middle bar than to the stem, so the bar would split: the left half into the stem, the right half up. With the wave, the whole bar sweeps left into the foot of the stem. A bar two rows thick flows row by row, each row into its own cell of the stem.

The second field of the options, the radius, limits the distance in cells on both steps. With 0 there is no limit, and nothing fades as long as the new symbol has at least one dot.

**Brightness**

A flying dot is drawn as a head and a tail, two discs whose brightness adds up. When several dots fly into one cell, the usual rule splits the brightness among them. That does not work for orphans: a bar of ten cells flowing into one would be ten times darker from the first frame. So an orphan keeps full brightness to the middle of its way and then fades to zero along a smoothstep curve. At the target their brightness adds up in the glow into a flash clipped at 255, which the phosphor smooths out. A linear fade from the start would look like the fade in place, only moving.

**Cost**

Planning a morph between any two of the weather symbols the clock shows, 42 × 39 cells, on the CYD (ESP32 at 240 MHz, ILI9341 on SPI at 40 MHz): 3.3 ms on average and 9.3 ms at most with merging, 2.6 and 7.7 ms without it. Such a pair has 57 orphans on average. With no limit all of them merge; with a radius of 8 cells, 88%, flying 3.7 cells on average; with 4 cells, 62%, at 2.4 cells. A plan is made once per transition; drawing the frames costs the same in both modes.

**The demo**

examples/glyph_morph_demo in the DGX repository shows one large symbol at a time on the CYD and morphs it into the next: six letters and the digits, the weather symbols (each by day and then by night, so that similar symbols come one after another), then Latin letters with umlauts and Cyrillic. The first sequence starts with R, P, B, F, E and L: in R → P, B → F and E → L a part of the letter goes, and these three pairs compare the two modes. The mode and the radius are two defines at the top of main/main.c. Letters are drawn in 17-pixel cells at about 67 frames a second, weather symbols in 5-pixel cells at about 45.

<https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/glyph_morph_demo>

## The flash cache: same code, twice the time {#log-253951}

The PDQ graphics test, the one TFT_eSPI and LovyanGFX ship as TFT_graphicstest_PDQ, on the CYD (ESP32-D0WD-V3 at 240 MHz, ILI9341 on SPI at 40 MHz, ESP-IDF 5.5.4, -O2). DGX 0.11.0 ran it in 3.19 s. The work after that release added 2.8 KB of code elsewhere in the library and changed nothing a pixel runs, and the test took 5.56 s. Setting every pixel of the screen one by one went from 0.65 s to 2.48 s. With the display code moved to IRAM both versions took 2.89 s: the code was the same, its place in flash was not.

**The cache**

Code and constants in flash are read through a cache of 32 KB: two ways, 32-byte lines, 512 sets of two lines. The address of a line modulo 16 KB picks its set. Two hot lines in one set fit. A third one, run by the same loop, pushes one of them out, and then every turn of the loop reads lines from the flash chip again.

Moving code around and flashing once per guess costs a flash for every guess. I wanted one build, one flash, one run, with all the code exactly where it was in the slow build.

**A profiler that moves nothing**

The profiler is one C file and a linker fragment that put all of it, code and data, in RAM. Nothing in the program calls it. The linker starts it: -Wl,--wrap=esp_log sends every esp_log() call to my function, which prints the line as usual and starts or stops the profiler on the log line of a given test. After linking, every symbol in flash was compared with the slow build by nm: same addresses, same section sizes. The pixel test took 2.50 s with the profiler and 2.48 s without it.

Every 97 µs a timer interrupt (TIMG1, in IRAM) records two values for the task under test. The first is the address it was interrupted at, taken from the frame FreeRTOS saved. The second is the register DPORT_PRO_DCACHE_DBUG2. ESP-IDF names its only field PRO_CACHE_VADDR and leaves the description empty. Trying it out showed that it holds the last address the cache served, as (MMU entry << 16) | offset. While the processor waits for a line, that is the address it missed.

One run of the pixel test gave 25 779 samples, 95.5% of them at six addresses. A script groups the missed addresses by cache set; a set with three or more hot lines is a collision.

The lines missed on every pixel in the slow build: the set, the address of the line, the code in it, the share of samples, and the set the same code had in 0.11.0.

- Set 336, 0x400d6a00, the loop of the test: 14.1%, set 336 in 0.11.0
- Set 336, 0x400dea00, dgx_scr_set_pixel_sb(): 17.5%, set 276
- Set 336, 0x400eea00, dgx_screen_with_bus_scroll_window(): 17.4%, set 248
- Set 333, 0x400da9a0, dgx_spi_sync_write(): 13.6%, set 275
- Set 333, 0x400de9a0, dgx_scr_set_pixel_sb(): 16.2%, set 274
- Set 333, 0x400ee9a0, dgx_screen_with_bus_send_range(): 11.4%, set 245

Six misses per pixel at about 5 µs each: 31 µs of the 32.5 µs a pixel took.

**Why the code lay there**

A pixel runs functions from three source files. The files linked between them took 16 KB. The functions that load no constants went 64 KB further still: the Xtensa linker places a .text section without a matching .literal section at the end of the wildcard statement that collects them. So the pixel path sat in three places a multiple of 16 KB apart, and in 0.11.0 many of its sets already held two of its lines. 2.8 KB more code elsewhere was enough to add the third.

**The fix**

The functions a display behind a bus runs for every window and every short transfer, and the shapes built from such windows (lines, rectangles, rounded rectangles, circles, triangles), are marked DGX_HOT: 71 functions when this was measured. The attribute puts each into a section .dgx_hot.<n>, and the component's linker fragment maps all of them to flash in one statement, so they end up in one contiguous piece. In this test the piece is 11.9 KB, 7.0 KB of it the path of a window. A piece shorter than 16 KB has at most one line in any set: hot lines of the library never evict each other, and the second line of each set is left to the program. On Xtensa the component is also built with -mtext-section-literals, which keeps the constants of a function next to it instead of in a pool at the start of the code in flash. No RAM is used, and the program is the same size.

![](3118841796975535476.png)

The PDQ test on the CYD in microseconds: the slow build, the same sources with the hot piece, and the display code in IRAM (21.3 KB), where the cache plays no part.

|  | Slow build | With the hot piece | Display code in IRAM |
| --- | --- | --- | --- |
| Text | 43 436 | 23 980 | 23 370 |
| Pixels | 2 482 691 | 656 521 | 654 312 |
| Lines | 1 211 913 | 602 564 | 601 928 |
| Circles (outline) | 111 344 | 50 693 | 50 481 |
| Triangles (outline) | 69 032 | 34 617 | 34 638 |
| Rounded rects (outline) | 42 413 | 22 899 | 22 759 |
| Total | 5 559 108 | 2 895 196 | 2 888 871 |

The fills and the logo are limited by the SPI wire and do not change. With the piece in place the profiler finds no address the processor waits at.

What it does not cover

Text, thick lines, ellipses and curves stay outside the piece, and so do the tables of fonts and pictures, which share the cache with code. A build can still lose time there. Handwriting is the worst case: with the code fixed in place and only the font tables moved around flash, a city name written with a 2-pixel soft pen takes from 3.80 to 4.58 ms. Curves and handwriting have options that keep their code in IRAM, CONFIG_DGX_BEZIER_IN_IRAM and CONFIG_DGX_HW_FONT_IN_IRAM.

On the other chips the piece is built too and changes little. On an ESP32-S3 with a round ST77916 every line of the test is within 0.2%: the S3 instruction cache has 8 ways in the ESP-IDF default. On the ESP32-P4 of the Guition JC1060P470 every line is within 0.5%, and pixels take 4% less.

What I took from it for measuring on the ESP32: two builds are not comparable. The same library in two builds that differed only in the test program wrote the same city name in 7.7 and 14.4 ms. Two variants of a function are compared inside one build, switched at run time.

The whole measurement is in the DGX documentation: <https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/benchmarks-en.md#where-the-code-lies-in-flash>

## Translucency on a display that is never read {#log-253997}

Translucent buttons over the picture of a game, a crossfade from one picture to another, a fade to black, the day of a scene turning into night, a soft-edged badge stamped over anything: DGX has calls for all of these. On an ESP32-P4 with a DSI display they are the easy case. The frame buffer lies in PSRAM, the chip reads it, and a translucent picture is mixed with what the frame buffer holds, by the PPA of the chip.

The CYD (ESP32-D0WD-V3 at 240 MHz, ILI9341 on SPI at 40 MHz) has neither of the two things that make it easy. It has no PSRAM: a small test program on it starts with 288 KB of free heap, the largest block 168 KB, and a frame of 320x240 in RGB565 takes 150 KB. And DGX does not read back a display behind SPI: what the display already shows is unknown to the program. This log is how the effects above work there, and what they cost; the video shows the two examples that use them.

**A frame of indices**

An 8-bit virtual screen holds one byte a pixel, 75 KB for the whole screen. Its table of 256 RGB565 colors is used only on the way to the display: the transfer fills one half of the bus buffer with colors while the DMA sends the other. A 320x240 frame is 30.7 ms of wire at 40 MHz, and the frame of examples/sprite_palette_demo reaches the display in 32.2 ms, about 28 frames a second, with the scene drawn anew every frame.

Changing the table changes the whole frame without redrawing a pixel. The demo runs a lap of day, dusk, night with lightning, dawn and a fade to black, and only the table changes. The palettes are kept as RGB888, and the table is mixed from them anew every frame, so a fade in many steps does not gather rounding errors.

The wire sets the pace for anything done to a pixel on its way: work that takes less than the wire needs for the other half of the buffer costs nothing.

**One translucent layer**

A screen can have one overlay layer: an 8-bit virtual screen that lies over a part of it, with its own table and one transparency for all of it. Index 0 is empty. Every picture put to the screen from a virtual screen is mixed with the layer on the way. It was made for buttons over the picture of a game, where the program owns the picture: drawing into the layer or moving it only marks the place, and the program puts that place again.

The mixing is in 32 steps. An RGB565 color is copied into both halves of a 32-bit word and masked with 0x07E0F81F: green in the high half, red and blue in the low one, each with free bits above it. One multiplication by a weight of 0 to 32 then mixes all three channels, and a shift by 5 and the same mask take them back. The color of each index times its weight is worked out once when the layer is set, so a pixel costs one multiplication, one addition and the masks. Each index may take its own share of the transparency, for the face of a button solid and its shadow faint; a layer where all indices weigh alike runs a loop without the table of shares, and an opaque layer one without multiplication.

The mixing alone, the processor only, a layer over the 320x240 screen, in µs a frame, with one weight for the whole layer and with a weight for each index:

| Layer | One weight | A weight for each index |
| --- | --- | --- |
| Three buttons | 3 450 | 3 601 |
| Half the screen | 7 060 | 7 384 |
| The whole screen | 12 721 | 13 370 |
| The whole screen, opaque | 8 538 | 13 370 |

In the second column the indices take different shares, so the layer is not opaque as a whole, and the last line takes the general loop.

Sent to the display with the layer over it, the same frame took 32.06 ms with an empty layer and 32.23 ms with the whole screen covered. 12.7 ms of mixing went under the 30.7 ms of the wire.

**Translucency without reading**

DGX_VSCREEN_ALPHA(a) in the flags of a transfer mixes the picture with what lies under it. Under a picture on a DSI display is its frame buffer, which the chip reads. Over SPI nothing is read, so black lies under it on the CYD. That makes a fade to black free: an 8-bit picture fades through its table, 256 colors mixed with black instead of 76 800 pixels.

A crossfade needs the first picture under the second, and the display cannot give it back. Two ways were measured on the CYD: pictures of 160x112 shown twice as large, 320x224 on the screen, 64 frames each, every frame at its own alpha. Milliseconds a frame:

- Picture A alone, the time of the wire: 29.94
- A faded to black: 29.94
- A and B mixed in a 16-bit virtual screen of 160x112, sent twice as large: 34.08
- B as the overlay layer at the alpha of the frame, A sent under it: 30.73

The layer is the fastest way, but a layer is not scaled: B must be drawn as large as the place it covers, 70 KB here against 35 KB of the 16-bit screen. Where memory is short, the 16-bit screen is the way.

The 16-bit way was slower at first. Mixing the 8-bit picture B into the 16-bit screen took 9.37 ms, eight times the 1.17 ms of putting A there without alpha. The mixing loop had been inlined into the large function of the transfer, and the compiler kept its values on the stack. Given a function of its own, marked noinline, the same loop took 2.70 ms, and the frame went from 40.7 to 34.1 ms.

**Shapes stamped as masks**

A shape drawn once into an 8-bit screen as amounts of ink, 0 for none and 255 for all, with edges softened by the soft pen or a font of 4 bits, is put over any picture by DGX_VSCREEN_MASK in one color: turned, larger, fainter. It needs to read what lies under it, so on the CYD the shapes go into a 16-bit virtual screen of the scene and that goes to the display. Twelve shapes over a picture take 50 ms a frame there.

**The demo**

examples/alpha_demo shows all of it in three scenes. On the CYD, ms a frame:

- Crossfade in a 16-bit virtual screen: 34.1
- Fade to black: 30.0
- Crossfade by the overlay layer: 31.8
- 12 soft shapes over a picture: 50.0
- Overlay over a scrolling picture: 30.2

The recipes are in the DGX README: "A palette, a fade and a flash", "Crossfade between two pictures", "A soft shape stamped anywhere" and "Translucent buttons over a picture", <https://github.com/jef-sure/esp32-component-dgx#a-palette-a-fade-and-a-flash>. The examples: <https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/alpha_demo> and <https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/sprite_palette_demo>.

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/XnsQS_IXfMc" title="YouTube" allowfullscreen></iframe></div>

## Slower than a pixel a frame {#log-254085}

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/wGSIKNf6B6g" title="YouTube" allowfullscreen></iframe></div>

Two DGX examples for the CYD (ESP32 at 240 MHz, ILI9341 on SPI at 40 MHz) draw a picture once into a texture and then put it onto four corners every frame. examples/texture_demo scales, turns and wobbles a card; its video is in the log "What dgx is" of the earlier project: [What dgx is](../living-water-en/index.md#log-252327). examples/flip_clock_demo drops the top half of a digit as the flap of a split-flap clock. The corners there are whole pixels, and every pixel takes the nearest texel. That is enough while the corners move several pixels a frame: the card of texture_demo is drawn into a 200x200 frame in 3.4 to 5.2 ms, at about 47 frames a second.

Slow motion is another matter. The needle of a dial that moves a third of a pixel a frame stands still for two frames and jumps on the third, and the edges of a card turning slowly crawl from pixel to pixel. Both need places between pixels, and a pixel on an edge that takes the share of it the shape covers. The list of what was missing came from tgx by vindar (<https://github.com/vindar/tgx>), a 2D and 3D library that has a soft variant of every primitive. tgx is LGPL and DGX is MIT, so I took the list and wrote the code anew. tgx draws on images in memory and can always read what is under a pixel. A display behind SPI cannot be read, so every soft call in DGX also needs a way to work without that.

**Sixteenths of a pixel**

The new calls take a struct and count places and sizes in sixteenths of a pixel, DGX_SUBPIXEL, from the top-left corner of pixel (0, 0). The centre of pixel x is 16x + 8. The old calls count whole pixels from pixel centres, so the disc of dgx_fill_circle(x, y, r) is the one with the centre 16x + 8 and the radius 16r + 8 in the new units, and both kinds of calls can draw on one screen. Every member but the place and the size defaults to zero: a shape of one opaque color with hard edges.

**A picture on four corners**

The old call, dgx_draw_texture_quad(), walks the two sides of the quad down the rows and spreads the texture evenly along each row. That is exact for a parallelogram. Any other quad comes out bent where a side ends at a corner, and a flap narrowing towards its far edge has no foreshortening. dgx_draw_texture_quad_with() maps a parallelogram affine and any other convex quad in perspective, as a plane seen at an angle.

The first version sent almost every turned card down the perspective path, with a division of floats for every pixel. The corners of a turned rectangle, each rounded to a sixteenth, are rarely an exact parallelogram. Now a quad whose corners are off a parallelogram by up to two sixteenths is mapped as that parallelogram.

The rest of the call:

- DGX_TEXTURE_BILINEAR mixes the four texels around the point of a pixel by distance.
- A texture of 8 bits is indices into a table of colors, with an opacity for each index. An alpha map, an 8-bit virtual screen, gives each texel an opacity of its own, and the two are multiplied.
- A quad is checked for convexity by the sign of the cross product at each corner. One that turns both ways, its sides crossing or bending inward, is refused. One with a corner where the sides do not turn is a triangle, and a square has no perspective map onto a triangle. It draws nothing, as a quad of no area does. A card flipping about its axis passes through such shapes when its corners are rounded, and an error there would fill the log.

The soft edge first took the share of a pixel from its distance to the nearest side, 0.5 + d. That is the rule of the soft pen of the earlier project ([Hard pen, soft pen](../soft-pen-en/index.md)), and it is right along a straight edge. At a corner it gives too much: the corner pixel of a square a quarter of a pixel off the grid got 0.75 of its color instead of 0.5625, and the tip of a thin parallelogram up to 10/32 too much. I compared three rules on four quads (a square off the grid, a turned rectangle, a thin parallelogram and a quad in perspective) against the share of every pixel counted by 32x32 points:

| Rule | Pixels off by more than 1.5/32 | Worst error |
| --- | --- | --- |
| Distance to the nearest side | 35 | 10/32 |
| Product of the shares of the four sides | 18 | 6/32 |
| The pixel square clipped by the quad | 0 | under 1.5/32 |

Where one side crosses a pixel, its share comes by a formula, with reciprocals worked out once per quad; where two or more do, the pixel square is clipped by them. On the Waveshare ESP32-S3-Touch-AMOLED-1.32 a soft card of 125x83 takes 2.69 ms with the nearest texel instead of 2.28, and 6.98 ms bilinear instead of 6.56. I took the exact area: a soft card and a soft polygon with the same corners now give the same pixels.

**Shapes**

Six calls draw shapes between pixels: a ring or a part of it with straight or round ends, a wedge (a line whose width changes from one end to the other, the needle of a dial), an ellipse, a rounded rectangle, any polygon, and a line through points. They share one rasterizer:

- A shape becomes an outline of straight edges in 1/256 of a pixel, relative to a whole pixel near the shape. Curves are cut into chords that lie within 1/64 of a pixel of the curve.
- Each row is done the way font rasterizers do it. An edge gives each cell it crosses the height it goes down that cell and the area it leaves to its left. Summing the heights from the left gives the share of every pixel past the cells, in whole numbers.
- A point is inside where the outline goes round it more times one way than the other. A five-pointed star drawn in one stroke has its middle filled. A row where the outline may go round a pixel twice is first cut into bands, so that pixel is counted once.
- A line through points is one shape with round joints, so a translucent line is as translucent at its joints as along its pieces. It goes straight from point to point, or along a smooth curve through the points (centripetal Catmull-Rom), or along a curve for the values of a chart that goes neither above nor below two neighbouring values (Steffen's monotone method).

The shares are exact, so a shape moved by whole pixels gives the same numbers, moved. A picture drawn in strips of rows, or under a clip, has no seams. The paint is a color or a linear or radial gradient, opaque or translucent, with hard or soft edges.

Soft edges and translucent paint are mixed with what the screen has where it can be read: a virtual screen, a DSI or RGB frame buffer, or the back screen in PSRAM that DGX keeps for some QSPI panels. On a display behind SPI they are mixed with a paper color the program gives, or a pixel is drawn in full once at least half of it is covered. The arc gauge got a soft variant that needs no reading at all. It knows its background, the color around the ring and the color of every step, so it mixes the edges with those. Its ring of green ink has 1624.0 pixels of ink against a true area of 1625.8; the hard ring has 1629.

**What the ESP32-S3 charged**

The soft calls were built on the Waveshare ESP32-S3-Touch-AMOLED-1.32 (an ESP32-S3 at 240 MHz, a round 466x466 CO5300 AMOLED on QSPI at 40 MHz). Its driver keeps the picture in a 16-bit virtual screen in PSRAM and sends what changed in step with the scan of the panel. The first card with the nearest texel took 0.72 µs a pixel. The old call takes 0.16.

- Bytes stored through a uint8_t pointer may alias anything, so the compiler reloaded every field of the loop's struct for each pixel. Storing uint16_t fixed that.
- A struct passed to a helper that is not inlined lives in memory, and so do its fields in the loop.
- A division of floats is a call to __divsf3 on the S3. Divisions became multiplications by reciprocals worked out once per quad.
- memcpy() of a float into an integer, the usual way to get at its bits, is a real call there too. A union is a move between registers: the radial gradient went from 0.89 to 0.48 µs a pixel.
- Building outlines was dominated by atan2f(), cosf() and sinf() for each point. Arcs are now stepped by a rotation, put back on the exact circle every 16 steps.
- Adding the alpha map made the inlined 8-bit loops 13 to 30% slower with no change in them: where the linker puts a hot loop again, as in the log on the flash cache ([The flash cache: same code, twice the time](#log-253951)). The S3 cache is another one, but the cure was similar: noinline and an alignment of 16 bytes for those loops.

A turned card now takes 0.18 µs a pixel with the nearest texel and 0.57 µs bilinear. The shapes, drawn into the screen in PSRAM, on the same board:

| Shape | Time, ms |
| --- | --- |
| dgx_fill_circle() of radius 100, hard, for comparison | 1.97 |
| A circle of radius 100, soft | 4.1 |
| The same circle in a radial gradient | 14.4 |
| The same circle, translucent | 6.0 |
| A ring of 270°, radii 81 and 95, round ends, soft | 3.5 |
| A star of radius 100 in one stroke, soft | 3.1 |
| A rectangle of 300x120 with corners of 20, soft | 3.2 |
| A needle of 74 pixels, 9 to 1.6 wide, round ends, soft | 0.7 |
| A line through 60 points, 3 wide, soft, smooth | 8.2 |

The comparison circle spends its time writing PSRAM. A soft edge also reads the pixel under it, and a gradient finds a color for every pixel.

**The demo**

examples/soft_shapes_demo runs eight scenes on that board. In most of them the left half draws a picture in whole pixels with hard edges, and the right half draws the same picture between pixels with soft edges: a dial with a slow needle, a star and a rounded rectangle in gradients, a chart scrolling at 6 pixels a second, a card faded out by an alpha map, a card turning slowly, a card flipping about its axis, three lenses of an 8-bit texture with translucent sectors, and the arc gauge.

The frame rate of each scene, and the time to draw each half of a frame, on the Waveshare ESP32-S3-Touch-AMOLED-1.32, in ms:

| Scene | FPS | Left half, hard | Right half, soft |
| --- | --- | --- | --- |
| Dial | 31.6 | 2.54 | 10.00 |
| Shapes | 24.4 | 10.77 | 10.83 |
| Chart | 35.4 | 0.77 | 8.81 |
| Faded card | 19.6 | 9.88 | 22.62 |
| Turning card | 35.7 | 2.44 | 7.00 |
| Flipping card | 34.5 | 1.99 | 8.19 |

A frame takes 12 to 13 ms more to send, the wait for the scan included. The soft dial costs four times the drawing of the hard one and still fits in a frame of 30 a second. The left halves of the shapes scene go through the same calls as the right ones, without DGX_PAINT_SOFT, so there soft edges cost almost nothing.

The code: <https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/soft_shapes_demo>.

The rules of the calls and their speeds are in the section "Shapes between pixels" of docs/api-en.md: <https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/api-en.md#shapes-between-pixels>.

## The display in a window on a PC {#log-254109}

![](2852431797276237859.png)

*Its title reads "DGX 320x240 | bus 7.7 ms a pass, 15.4 at most, 28 transfers | heap 4.9 KB, 7.0 at most". The times on the glass are measured on the PC; the title gives what the bus of a CYD would carry*

An effect is written by trial: change a number, look, change it again. With a board on the desk each look is a build, a flash and a wait for the board to start. The videos of the two previous logs were made without a board: the examples ran on a PC, in a window that stands for the display. This log is about [that window](https://github.com/jef-sure/esp32-component-dgx/tree/main/host/window), which is a part of [DGX](https://github.com/jef-sure/esp32-component-dgx).

**A panel, not a picture**

The simple way is a frame buffer on the PC shown by SDL. Drawing on it would take none of the paths it takes on the board, and an effect that looks right there could still be slow or wrong on a CYD (ESP32 at 240 MHz, ILI9341 on SPI at 40 MHz). So the window is a panel. Its screen is made by dgx_panel_init(), the call that makes the screen of an ILI9341, from a description of a panel. Its bus is a model of a controller of the MIPI display command set. It takes the address window of columns and rows, the memory write, the orientation and the pixel format as commands, and puts the pixels into the glass where the ILI9341 would put them. Whatever is drawn goes through the address window of the panel, the buffer of the bus, 4736 bytes at 40 MHz as on the CYD, and its pieces. The panel scrolls itself by its own commands, as the ILI9341 does.

Like a panel on SPI, the window is not read. A soft text without a paper color is cut to one bit there, as on the board, so the window shows what the board will show, limits included.

The program is the one for the board. Only the lines that make the screen differ:

```
#ifdef DGX_HOST_WINDOW
    // the glass of the CYD upright, SPI at 40 MHz; the board held turned, as the screen lies on it below
    const dgx_host_screen_options_t cyd = {.turn = 270};
    dgx_screen_t *scr = dgx_host_screen_init(240, 320, 16, &cyd);
#else
    dgx_bus_protocols_t *bus = dgx_spi_init(SPI2_HOST, SPI_DMA_CH_AUTO, 13, 12, 14, 15, 2, 40000000, 0);
    dgx_screen_t *scr = dgx_ili9341_init(bus, GPIO_NUM_NC, 21, 16, DgxScreenRGB);
#endif
    dgx_screen_orientation(scr, DgxScreenRightLeft, DgxScreenTopBottom, true);
```

The window is shown and its events are read in the waits of the program, vTaskDelay() and dgx_delay(), and every 50 ms while pixels go, so a program that never waits is shown too.

**What the title tells**

A PC draws many times faster than the chip, so the time a frame takes there says nothing about the board. Every speed figure in this series is measured on a board. What the window can tell is what the board does not have to be asked about: how long the bytes sent would keep the bus busy, and how much memory the program holds.

The title shows the time on the wire of each pass, from one wait of the program to the next, on average and at most over the last half second. The bus is cut into transfers as the SPI and QSPI buses of DGX cut it, and each transfer costs what it costs on the board above its bits:

- 0.75 µs for a short transfer by the registers of the SPI host. On the CYD one byte that way takes 0.95 µs, of which 0.2 µs is the byte on the wire.
- 25 µs to start a piece of pixels by DMA.
- A picture kept as a const array is counted as copied through the buffer of the bus. On the board it lies in flash, and DMA does not read flash.

On QSPI every transfer starts with an opcode and an address on one line, and only the pixels go on four; the window counts it that way when told the bus has four lines. When the program ends, the same figures for the whole run go to the log. examples/morph_demo, which morphs words drawn in dots, after 8 seconds:

```
I DGX HOST: window 1: a glass of 240x320, 16 bits; the bus of the board SPI at 40.0 MHz, its buffer 4736 bytes
I DGX HOST: window 1, 320x240, SPI at 40.0 MHz: passes that sent something: 5180; a pass 3.99 ms on average, 3.67 on the wire, 36.0 transfers by the registers at 0.75 us and 12.0 pieces by DMA at 25.0 us; 31.55 ms at most (153613 bytes in 40 transfers)
I DGX HOST: memory: 46600 bytes held now, 47024 at most at once, the largest block 4736
```

The longest pass is the first one, the whole screen filled black.

**Memory as on the board**

malloc() and its kin are wrapped at link time, so the window counts what the program and DGX hold, without its own memory and SDL's. DGX_HOST_HEAP_MAX and DGX_HOST_BLOCK_MAX in the environment limit the total and the largest block, and an allocation over them gets NULL, as on the board. heap_caps_get_free_size() and heap_caps_get_largest_free_block() answer from those limits. The same demo given 30000 bytes:

```
W DGX HOST: no memory for 760 bytes: 29264 held, DGX_HOST_HEAP_MAX 30000, DGX_HOST_BLOCK_MAX 0
E dgx_morph_demo: Unable to allocate morph renderers
```

**Two builds**

The first is a Makefile beside main/ that includes host/dgx_host.mk and builds the program with the PC's compiler and SDL2. It needs a shell where ESP-IDF is not activated: its linker cannot link programs for the PC. There are no tasks and queues there, only app_main(), the timer and the waits.

The second is ESP-IDF itself with its linux target. The program is then the ESP-IDF project as it is, with FreeRTOS, its tasks, queues and log, and DGX builds the window in place of its buses and drivers. Two things there were not obvious:

A word of a FreeRTOS stack is 8 bytes on that target, and the task's thread runs on that stack. SDL with the NVIDIA GL driver crashed on the default stack of the main task; the examples give it 16384 words, 128 KB, and dgx_host_screen_init() refuses a task with less than 48 KB left, with a message instead of a crash.  
Only one task calls SDL: the one that makes the first window. It makes the other windows too, and shows them all in its waits and while it sends pixels. Other tasks may draw on them.

**The rest of a board**

Every dgx_host_screen_init() makes a window with a bus of its own, so a board with two displays is two windows side by side.  
The mouse stands for a finger on the touch panel, in pixels of the glass as a touch controller reports them, and the keyboard for the buttons of the board.  
A script of keys and mouse presses with their times, DGX_HOST_SCRIPT, runs the program with nobody at the computer, in CI. DGX_HOST_SHOT writes the glass to a file when the program ends.  
A window with no bus stands for a display on MIPI-DSI: no wire time, 24 bits a pixel, and a screen that is read as a frame buffer is, so soft edges are mixed with what it shows.

The newcomer track of DGX, First steps (<https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/first-steps-en.md>), runs every step first in the window and then on the board, on Linux and macOS, and under WSL2 on Windows.

**The videos**

For the videos of the two previous logs the window gave the pixels and a small wrapper gave the time. The example's code was taken as it is, with the display replaced by a window and the clock replaced by one that gives every frame of a scene the time that scene took on the board, from the example's README. The glass was taken 60 times a second of that clock and piped into ffmpeg. The motion in those videos therefore has the pace of the board, and the pixels are those DGX draws on it, because the window takes the board's paths: not read for the CYD, read for the AMOLED, whose driver keeps the picture in PSRAM.

[The whole description, with every option and variable](https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/host-window-en.md)

## A pair of pixels outside the window {#log-254155}

The Guition [JC4827W543](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc4827w543c) is a 4.3-inch board with an ESP32-S3 and a 480x272 IPS panel, driven by an NV3041A controller over QSPI. Now and then the panel writes a pair of pixels, one 32-bit word, just outside the window it was given. Next to a window rewritten about 70 times a second, such a pair appears within 10 to 20 minutes. This log is about how I made sure that DGX sends the right data, what I tried against the pairs, and what a program should do about them.

**How the panel takes data**

A program tells the panel a window, the rectangle to fill, by its columns (the command CASET) and its rows (RASET), and then sends the pixels of it. This panel has no D/C line to tell commands from data. Every transfer starts with an 8-bit opcode and a 24-bit address, and the command of the panel is the middle byte of that address. A command and its parameters go with opcode 0x02 on one line, pixels with 0x32 on four lines. The first piece of a window carries 0x2C, the memory write; every later piece carries 0x3C, the memory write continue, so a picture larger than the bus buffer goes in pieces.

![](8255381797355361748.png)

*0x2A is CASET, the columns of the window*

The datasheet (v1.2 of 2022-10-11) is wrong in places:

- 0x2C, 0x3C and the software reset 0x01 are missing from its command list. The panel takes all three.
- The table in section 6.3.4 puts the address of opcode 0x32 on four lines in 6 clocks, and figure 6.4.12.1 puts it on one line in 24 clocks. The panel takes only the second. With the first, it ignores the pixels.

The panel also reloads its factory defaults while it wakes up, in the 120 ms after SLPOUT. The first driver in [DGX](https://github.com/jef-sure/esp32-component-dgx) wrote the orientation once, among the maker's registers before SLPOUT. The reload took it away, and the orientation the program asked for never reached the running panel. The IPS glass also needs the inversion on, or its colors come out negative. Both commands now go after SLPOUT.

The datasheet asks for a clock below 40 MHz. The board I have draws right at 40 MHz, and at 80 MHz the picture ripples. It is the pixels that fail there, not the commands: with all the commands at 40 or 20 MHz and only the pixels at 80 MHz, the picture ripples just the same.

**The fault**

On a screen redrawn every frame, a wrong pixel is gone by the next frame, so the fault shows only where nothing is drawn: around a window. To see it, I drew a one-pixel frame just outside each window and watched for pixels of the frame that got overwritten. The stray pixels come in pairs, above the window or to the left of it in the upright picture. Some of them are of a wrong color, green or purple.

The panel does put pixels outside a window when it gets too many. A window on this panel does not wrap around: 32 extra clocks sent on purpose after the last pixel of every window appear as dots next to the windows. The stray pairs look much like them, as if the panel now and then took one word more than it was sent.

**The wrong explanation**

The first QSPI driver of [DGX](https://github.com/jef-sure/esp32-component-dgx) sent every piece of a window under a chip select of its own, and stray pixels came near the start of windows. I blamed 0x3C: I thought the panel did not take a continued write once the chip select had risen. The maker's driver, from the Arduino_GFX in the board's package, writes pixels another way. It sends 0x2C alone as a command, then all the pixels of a window under one chip select that it drives as a GPIO, with no opcode or address on the later pieces. [DGX](https://github.com/jef-sure/esp32-component-dgx) 0.9.0 did the same. The stray pairs did not go away.

Two tests on a PC then showed that the data [DGX](https://github.com/jef-sure/esp32-component-dgx) sends is right. test_life_panel runs the animation I watched on the board, generations of the Game of Life that morph into one another, with the same patterns, screen size and bus buffer, and every frame goes to a model of the panel that fills its memory as the commands tell it to. After every frame the memory of the model matches a virtual screen drawn the same way, pixel for pixel, and no pixel lands outside a window. test_frame_to_panel checks the same for frames sent from a virtual screen under an overlay. And [DGX](https://github.com/jef-sure/esp32-component-dgx) is not alone: a user of the board with the maker's Arduino_GFX had [what looks like the same fault](https://github.com/thelastoutpostworkshop/support/issues/1), remnants of a logo left on the screen after it changed.

On the board, nothing I tried removed the pairs. I judged each change by the frame around the window.

Changes tried on the [JC4827W543](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc4827w543c) at 26.7 MHz unless the row says otherwise, and what became of the stray pairs:

| Change | Effect |
| --- | --- |
| Clock 16 MHz instead of 26.7 MHz | as before |
| 0x2C alone, then all pixels under one chip select after a single 0x3C header, as Arduino_GFX does | as before |
| A new window and 0x2C with every piece | as before |
| CASET and RASET sent again with every frame | as before |
| Window bounds even or odd | as before |
| Pauses of up to 1 ms between pieces | as before |
| More, shorter pieces to a frame | still there, some off in color |
| SPI mode 1 | still there |
| The weakest drive of the QSPI pins | still there |
| No MX and MY mirroring (the picture upside down) | fewer, but still there |
| Each window written at a fixed time after the TE pulse | none seen within a few minutes, which does not rule them out |

**Back to the chip select of the SPI hardware**

The held chip select of 0.9.0 had two faults of its own, found by reading its code again. When another device shared the SPI host, its transfer could go into the panel too, because the panel's chip select was still low. A window left unfinished kept the chip select low, and on an SPI host set up by the program it also kept the host locked, so a read from an SD card on that host by the same task would wait forever.

That made me test 0x3C by itself. The datasheet asks for the chip select to go low 10 ns before the first clock edge and to stay low 30 ns after the last one (TCSS and TCSH). With cs_ena_pretrans and cs_ena_posttrans at 0, the ESP32-S3 raises it about half a clock after the last edge: 12 ns at 40 MHz. The first QSPI driver of [DGX](https://github.com/jef-sure/esp32-component-dgx) had used the chip select of the SPI hardware with exactly that short hold. With the hold set to one clock before and two after, 25 and 50 ns at 40 MHz, a window written in 89 pieces of odd lengths, each one going on with 0x3C, came out exact. So the panel takes 0x3C after the chip select rises; I had only ever seen it fail together with a hold shorter than the datasheet asks for. [DGX](https://github.com/jef-sure/esp32-component-dgx) 0.9.1 went back to the chip select of the SPI hardware, with that hold, and the stray pairs came about as often as with every other scheme.

![](3778711797354712451.png)

**What a program should do**

Send whole frames. A window of the whole screen has no outside for a stray pair to land in, and a wrong pixel inside it lives until the next frame. The maker's own demos draw into a full-screen canvas and send all of it, and the user with the logo cured it the same way. In [DGX](https://github.com/jef-sure/esp32-component-dgx) that is a virtual screen of 480x272 in PSRAM, 261,120 bytes at 16 bits, drawn and then sent with dgx_vscreen_to_screen() every frame.

A whole frame can go two ways. It can be copied through the bus buffer in internal memory, half a buffer at a time, while the other half is on the wire. Or it can go by DMA straight from PSRAM, with nothing copied. At 40 MHz on four lines, 20 MB/s, DMA from PSRAM falls behind on the first frame, so [DGX](https://github.com/jef-sure/esp32-component-dgx) copies there. At 26.7 MHz and below it keeps up even while the other core writes PSRAM all the time.

A whole frame of 480x272 at 16 bits, from a virtual screen in PSRAM, on the JC4827W543 with ESP-IDF 6.1 and octal PSRAM at 80 MHz, at each clock and way: the time of a frame in ms, the share of the sending core left free, and that share while another task on the other core writes PSRAM the whole time:

| Clock | Way | Frame, ms | Core free | Core free, PSRAM busy |
| --- | --- | --- | --- | --- |
| 40 MHz | copy | 13.89 | 58.8 % | 5.8 % |
| 26.7 MHz | copy | 20.81 | 68.4 % | 28.9 % |
| 26.7 MHz | from PSRAM | 20.35 | 92.4 % | 89.1 % |

The panel shows a frame every 15.6 ms, so 40 MHz is the clock for a picture that moves. 26.7 MHz is within the datasheet and, sent straight from PSRAM, leaves the sending core nearly free. The clock does nothing against the strays: they come as often at 16 MHz as at 26.7.

**Three more findings on this board**

- The TE line. The panel marks each frame it shows on its TE line, which reaches GPIO0 of the board through a 0-ohm resistor. TEON alone does not turn it on: the output stays off until bit 4 of register 0xE7 is set on the maker's page of registers (0xFF = 0xA5, then 0xE7 = 0x10, then 0xFF = 0x00). TEON does nothing while TE is already on, so TEOFF has to come first to change its mode.
- GPIO0 under ESP-IDF 6.0 and 6.1. The SPI driver there treats a quad bus as an octal one: it tests flags & SPICOMMON_BUSFLAG_OCTAL, which is true for a quad bus too. With data4 to data7 left at 0, it connects four more SPI outputs to GPIO0, the TE line of this board, and logs "GPIO 0 is conflict with others and be overwritten" three times. DGX now leaves the quad flag out, which avoids it, and checks the pins itself. ESP-IDF 5.5.4 and 5.5.5 do not have the fault.
- 18 bits a pixel. The panel takes RGB666, but once it runs it accepts a new pixel format only between 0xFF = 0xA5 and 0xFF = 0x00. Sent alone, COLMOD is ignored and the panel stays in the old format: a 16-bit frame sent to a panel still at 18 bits comes out squeezed to two thirds of the width, three times over. At 40 MHz an 18-bit frame takes 20.6 ms, longer than the panel takes to show one.

The cause of the stray pairs is still not known. The data [DGX](https://github.com/jef-sure/esp32-component-dgx) sends is right, a user of the maker's driver met what looks like the same fault, and neither the clock nor the way of writing changes it, so I put it down to the panel or its board. Whole frames hide it. Everything measured and tried, with the start sequence, the pins and the rest of the board, is in [the note on this panel](https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/nv3041a-en.md).

## The same test beside LovyanGFX {#log-254156}

![](2458651797356884408.png)

*The PDQ test drawn straight on the display, the sum of its fourteen lines. Shorter is faster. DGX 0.9.3 is the version before the change described below*

[TFT_eSPI](https://github.com/Bodmer/TFT_eSPI) and [LovyanGFX](https://github.com/lovyan03/LovyanGFX) ship the same graphics test, TFT_graphicstest_PDQ. It draws fourteen kinds of things, from filling the screen to setting every pixel of it alone, and prints the time of each. I [ported it](https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/graphicstest) to [DGX](https://github.com/jef-sure/esp32-component-dgx), figure by figure, with the same sizes, colors and order, and ran it beside LovyanGFX on three boards, one for each kind of bus: SPI, QSPI and MIPI-DSI. A time ends when the display has the last pixel. [DGX](https://github.com/jef-sure/esp32-component-dgx) is my library, so the settings of every run are given, and the test can be repeated.

**Eleven seconds**

On the [CYD](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/cyd_s028r) (ESP32 at 240 MHz, ILI9341 on SPI at 40 MHz) DGX 0.9.3 took eleven seconds for the test. LovyanGFX takes under two. The fills were as fast as anyone's, because there the wire decides: a full screen is 30.7 ms of it at 40 MHz. All the rest went into small figures.

Before its pixels a panel is told the window, the rectangle they fill. A small figure is many small windows, and a single pixel is a window of its own: the column command, its four bytes, the memory write command and two bytes of color, four transfers in all when the row has not changed. [DGX](https://github.com/jef-sure/esp32-component-dgx) sent each of them through the SPI master driver of ESP-IDF, and that driver is made for long transfers. I measured what one byte costs on the [CYD](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/cyd_s028r): 12.3 µs by spi_device_polling_transmit(), and 0.95 µs when the program writes the registers of the SPI host itself. The byte is on the wire for 0.2 µs.

So now a display that is alone on its SPI bus takes the bus once and keeps it, and commands and short pixels go by the registers. Long runs of pixels still go by DMA through the driver, where its overhead does not matter. The same test takes 2.86 s now. Lines went from 4.19 s to 0.60, single pixels from 4.20 s to 0.62, text from 123 ms to 23.

LovyanGFX does the whole test in 1.89 s and TFT_eSPI in 1.94. The difference that is left is in the small windows again: a pixel set alone takes 8.1 µs with [DGX](https://github.com/jef-sure/esp32-component-dgx) and 3.0 µs with LovyanGFX. Part of it is the registers. TFT_eSPI writes whole registers of the ESP32. DGX goes through the spi_ll functions of ESP-IDF, which change one field at a time, because the layout of the registers differs from chip to chip and those functions know them all. The other part is the way every drawing takes: through the functions of a screen and of a bus, the same code for a virtual screen, an SPI panel and a DSI panel. I could write a separate path for SPI on the ESP32. I would then have two of everything to keep right, so I left it.

**QSPI**

The second board is the Guition [JC4827W543](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc4827w543c) (ESP32-S3 at 240 MHz, NV3041A on QSPI), the one from the previous log. Both libraries ran it at 32 MHz, the clock LovyanGFX's file for this board sets.

Here [DGX](https://github.com/jef-sure/esp32-component-dgx) takes 3.53 s and LovyanGFX 7.26. The same shared code now gets the benefit of what was done for SPI. A window on QSPI costs more, since every transfer begins with an opcode and an address of 32 bits on one line. DGX sends the memory write in the header of the pixels, and does not send bounds of the window that have not changed. LovyanGFX selects the chip four times for a pixel: for the column, for the row, for the memory write alone, and for the pixel with a second memory write. A pixel set alone takes 9.3 µs with DGX and 25.9 µs with LovyanGFX.

These are times of LovyanGFX with corrections. With its own file for the board the colors came out inverted, windows landed in wrong places and single pixels were lost. I ran it in SPI mode 0, with invertDisplay(true), and without the four bytes it sends after the pixels. I found the causes in its code and [reported them](https://github.com/lovyan03/LovyanGFX/issues/1037).

**MIPI-DSI**

The third is the Guition [JC8012P4A1C](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc8012p4a1c): an ESP32-P4 at 400 MHz and a JD9365 panel of 800x1280. A library draws here into a frame buffer in PSRAM, which the chip sends to the display all the time by itself. What counts is the cache and who does the filling. LovyanGFX has no class for this panel, so I gave its Panel_DSI the start sequence and the timing of [DGX's](https://github.com/jef-sure/esp32-component-dgx) driver.

[DGX](https://github.com/jef-sure/esp32-component-dgx) takes 2.07 s, LovyanGFX 3.45. Most of the difference is large rectangles. DGX gives them to the PPA, the Pixel-Processing Accelerator of the chip: a full screen takes 5.2 ms, and 27.7 ms when the processor fills it, as in LovyanGFX. A single pixel costs both libraries 0.25 µs. LovyanGFX is faster in the outlines of triangles, and in lines, 1.4 times, when they are drawn in one batch. Its own sketch draws the whole test as one batch; run like that, the totals are 1.91 s and 2.91 s.

The two also look different while they draw. What the processor writes into the frame buffer stays in the cache until it is written back, and the display shows only what has reached PSRAM. LovyanGFX writes the cache back once, at the end of a batch. Until then pieces of the picture reach PSRAM in the order the cache drops them, so a long drawing comes up scattered, with holes that fill in later. I saw that on this board with [DGX](https://github.com/jef-sure/esp32-component-dgx) when I turned its own writing back off. DGX writes the cache back along the way, each time it has drawn as much as the cache holds, and the picture appears in the order it is drawn. In the pixel test that costs 8 ms of 252, and the times above include it.

The PDQ test drawn straight on the display. On the [CYD](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/cyd_s028r) LovyanGFX holds the bus through the whole run, as its sketch does; on the other two boards every call is on its own. The totals in seconds, [DGX](https://github.com/jef-sure/esp32-component-dgx), then LovyanGFX:

| Board | DGX | LovyanGFX |
| --- | --- | --- |
| [CYD](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/cyd_s028r), ILI9341 on SPI at 40 MHz | 2.86 | 1.89 |
| [JC4827W543](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc4827w543c), NV3041A on QSPI at 32 MHz | 3.53 | 7.26 |
| [JC8012P4A1C](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc8012p4a1c), JD9365 on MIPI-DSI | 2.07 | 3.45 |

On the two newer boards both libraries were built with ESP-IDF 5.5.4 and -O2, LovyanGFX in its version 1.3.1. On the [CYD](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/cyd_s028r) [DGX](https://github.com/jef-sure/esp32-component-dgx) was built the same way, and LovyanGFX 1.2.7 with the Arduino core 2.0.17 and its -Os. Its times there are within 10 % of a run someone else published for the same board.

**Without flicker**

The test draws straight on the display, and an animation drawn so flickers in every library, however fast the bus: what is drawn piece by piece is seen piece by piece. A [DGX](https://github.com/jef-sure/esp32-component-dgx) program draws the picture in memory and sends it whole. So I ran the test a second time that way. Each of its fourteen pictures is drawn into an 8-bit virtual screen, and sending the whole screen is added to the time.

On the CYD, which ran this part with [DGX](https://github.com/jef-sure/esp32-component-dgx) alone, the total falls from 2.86 s to 0.55. Sending the screen takes 32 ms, and that is most of every line of the test **but the one of single pixels**. A pixel set in memory costs 0.47 µs instead of 8.1, and the thousands of small windows are gone.

On the [JC8012P4A1C](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc8012p4a1c) the same run takes 1.78 s with [DGX](https://github.com/jef-sure/esp32-component-dgx) and 3.11 s with a sprite of LovyanGFX: an 8-bit picture of 800x1280 reaches the display in about 40 ms with one and about 120 ms with the other. On the [JC4827W543](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/jc4827w543c) the two are level, 0.42 and 0.41 s, but the sprite of LovyanGFX does not come out right there: it goes to the panel in pieces, and each piece starts from the top again. That is in the report too.

[All the tables, with the fourteen lines for each board, how they were measured, and more boards are in the DGX benchmarks](https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/benchmarks-en.md).

## JPEG on the ESP32-S3: from 44 ms to 10 {#log-254215}

![](347181797442618903.png)

*The same picture after each change, 320x240, 4:2:0, into a screen in PSRAM. The dashed line is Espressif's esp_new_jpeg on the same board*

I wanted to show the frames of a camera on an ESP32-S3, and a camera hands them over as JPEG. [DGX](https://github.com/jef-sure/esp32-component-dgx) draws JPEG with its own copy of TJpgDec, the small decoder of [ChaN](https://elm-chan.org/fsw/tjpgd/). It is plain C, needs a few kilobytes and works on every chip. On a JC3248W535 (ESP32-S3 at 240 MHz) it took 44 ms for a picture of 320x240, and that is before anything is sent to a display. Espressif's esp_new_jpeg 1.0.2, a precompiled library written with the vector instructions of the S3, takes 17.3 ms for the same picture on one core.

This log is how the copy in [DGX](https://github.com/jef-sure/esp32-component-dgx) got to 10.2 ms. Unless I say otherwise, the times are of that one picture on that board: quality 85, color stored at half the size both ways (4:2:0), decoded into a 16-bit virtual screen in PSRAM.

**Where the time went**

A JPEG is stored in blocks of 8x8. To get pixels a decoder does three things. It reads the Huffman codes, which give the numbers of a block. It runs the inverse cosine transform, the IDCT, which makes 64 values of brightness or color out of them. Then it puts brightness and color together into pixels. I timed the three on a similar picture, which took 45.6 ms: 9.0 for the codes, 16.5 for the IDCT, 20.2 for the pixels and writing them.

No part stood out, so each of them had to get faster.

**Both cores**

The codes have to be read in order, because the place of one is known only when the one before it has been read. The rest can wait for another core. For the time of the call [DGX](https://github.com/jef-sure/esp32-component-dgx) starts a helper task on the other core. At first the helper read the codes and ran the IDCT, and the task that called made the pixels. They pass the blocks through a ring of eight pieces. The time fell from 44 ms to 27.7.

**Vector instructions**

The S3 has registers of 128 bits and instructions that work on eight 16-bit numbers at once. The compiler does not use them by itself, so this part is assembly. The IDCT on 16 bits, eight columns at a time, takes 276 cycles a block, where the C code took 1386. The colors go the same way, sixteen pixels of a row in one pass. With both, the picture took 16.6 ms.

Sixteen bits are less exact than the 32 of the original. I compared the pixels of photos: 98 to 99 % of the RGB565 channels are the same, and the rest are one step off. A program that needs the pixels of the original to the bit asks for them with a flag, DGX_VSCREEN_EXACT, and waits 16.1 ms today.

**Sharing the work**

After that it was mostly a matter of not doing things twice and of keeping both cores busy.

- Straight into the screen. The pixels used to be made in a small piece and copied. When the picture goes into a 16-bit screen in memory, they are now written where they belong. Short Huffman codes, up to 8 bits, are found by one look into a table, as libjpeg does it. That gave 15.5 ms.
- A new split. The helper had become the slow side. Now it only reads the codes and writes down what they give, as a short list for each block: the place and the value of every number that is not zero. The task that called turns the lists into blocks and the blocks into pixels. When it falls behind, the helper makes the color blocks for it. That gave 13.6 ms.
- Codes with their values. A code and the value after it, when both fit into 9 bits, are read by one look into another table, as stb_image does it. The lists are laid out so that the vector instructions can load them directly. That gave 12.1 ms.

![](3421321797442750978.png)

*How the two cores share the work, at first and after the new split. The widths are not times*

**Two cores, one cache**

Then I tried to make the reading of the codes faster still, with a tighter loop written three different ways. All three were slower. At this quality a block is about 17 bits long on average, a handful of codes, so the loop hardly gets going, and what I added around it cost more than it saved. I took all three out.

What helped had nothing to do with the arithmetic. The two cores of an S3 run their code from flash through one instruction cache, 16 KB in the default setting. One core was running the code that reads, the other the code that makes pixels, and they kept pushing each other's code out of the cache. With the decoder's main file in internal RAM the picture takes 10.2 ms instead of 12.1. When the decoder runs on one core, the same move changes nothing.

It costs 11.5 KB of internal RAM, and CONFIG_DGX_JPEG_IN_IRAM turns it off. For the time of the call the decoder takes another 15 to 24 KB, the stack of the helper included.

The second core is a good part of the result. On one core [DGX](https://github.com/jef-sure/esp32-component-dgx) takes 16.6 ms for this picture, close to the 17.3 of esp_new_jpeg. A program that needs the other core for something else turns the helper off and is left with that.

A larger picture, 1280x720 at quality 80 and 4:2:2 (color at half the width), takes 128 ms into memory on the JC3248W535, where it took 566. With esp_new_jpeg it takes 203.

**What is not seen**

A photo is often larger than the screen, or only a part of it has to be drawn. Decoding all of it would be a waste. The codes outside that part still have to be read, because without them the place of the next ones is not known. But that is all [DGX](https://github.com/jef-sure/esp32-component-dgx) does with such blocks: no IDCT, no colors, no pixels. And once it is past the lowest row that is seen, it stops, and the rest of the file is not even read.

On a CYD (ESP32, ILI9341 on SPI at 40 MHz) a photo of 320x240, which fills the screen exactly, takes DGX 39 ms. A photo of 464x464 has almost three times as many pixels, but only its middle is seen, and it takes 51 ms. LovyanGFX 1.2.7, which uses an older TJpgDec, takes 76 ms for the first photo and 168 ms for the second.

The same thought works inside a block. Most of its numbers are zero, and on a chip without vector instructions the IDCT skips a column that has nothing but its first number. In a photo that is more than half of the columns.

**All the way to the screen**

Up to here the picture only had to get into memory, and 10.2 ms is the time of that. To be seen it also has to be sent to a display, so the times below are longer. They are from another board, the Waveshare ESP32-S3-Touch-AMOLED-1.32, with the same chip and its display on QSPI at 80 MHz. The same picture is on the glass there 15.1 ms after the call: about 10 to decode it and 5 to send it, 3.8 of them for the wire alone. With esp_new_jpeg in place of DGX's decoder it takes 21.9.

I tried two other kinds of JPEG as well. One keeps the color at full size, so there is twice as much to decode. The other is grayscale and has no color at all.

A picture of 320x240 decoded and shown on the ESP32-S3-Touch-AMOLED-1.32, from the call to the last pixel on the glass, in ms: with DGX's decoder, then with esp_new_jpeg.

| Picture | DGX | esp_new_jpeg |
| --- | --- | --- |
| 4:2:0, color at half the size both ways | 15.1 | 21.9 |
| 4:4:4, color at full size | 21.1 | 28.6 |
| Grayscale | 14.5 | 18.8 |

The ESP32 of a CYD has no vector instructions, but it has two cores, and the look-up tables for the codes work there too. Of the 39 ms it takes there for a picture of 320x240, 30.7 is what the SPI wire needs for the pixels.

[DGX](https://github.com/jef-sure/esp32-component-dgx) takes esp_new_jpeg now only when a program asks for it. An ESP32-P4 has a JPEG decoder in hardware, and there [DGX](https://github.com/jef-sure/esp32-component-dgx) uses that one first.

- [How to draw a JPEG from memory, a card or the network, and the rest of the times](https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/api-en.md#jpeg-pictures).
- [The decoder itself](https://github.com/jef-sure/esp32-component-dgx/tree/main/src/jpeg).

## Sixty frames a second, until Wi-Fi starts {#log-254460}

![](45351797842299150.jpg)

*The board with a still frame of examples/soft_shapes_demo: one card turned by two drawing calls of DGX*

The [Waveshare ESP32-S3-Touch-AMOLED-1.32](https://github.com/jef-sure/esp32-component-boards/tree/main/catalog/boards/esp32_s3_touch_amoled_1_32) is an ESP32-S3 at 240 MHz with a round AMOLED of 466x466 on QSPI. The controller of the panel is a CO5300. It keeps the picture in memory of its own and shows it 60 times a second, but it does not take every rectangle a program sends: some come out slanted, some not at all. So [DGX](https://github.com/jef-sure/esp32-component-dgx) keeps a copy of the whole picture in PSRAM and sends the panel only rectangles it takes.

This log is about what came of that copy. The first part is why it was chosen over the other ways. The second is how it let [DGX](https://github.com/jef-sure/esp32-component-dgx) put whole frames on the panel without a tear, first at 40 MHz and then at 80. The third is why the frame rate fell to half when Wi-Fi was busy, and what brought it back: the copy is in PSRAM, and on an ESP32-S3 the code of Wi-Fi is fetched from flash over the same bus.

### A copy of the picture

The CO5300 does not draw every window it is told. (A window is the rectangle a program names before it sends the pixels.) I found that out with test pictures. A window one column wide or one row high draws nothing at all. One whose first and last columns are both odd comes out slanted, each row slipped a little against the one above. The vendor's code sends only windows that start on an even column and row and end on an odd one.

For a library that draws single pixels and lines one pixel wide, that is the main problem of this panel. Every window has to be widened to whole pairs of columns and rows, and the pixels added by widening have to come from somewhere. There were three ways to get them.

The cheapest is not to widen at all and send only windows that already fit. LovyanGFX does that with this panel when it has no frame buffer: its Panel_AMOLED leaves out a window that starts on an odd column or has an odd width (setWindow in src/lgfx/v1/panel/Panel_AMOLED.inl). It costs no memory, but a pixel in an odd column is not drawn at all. LovyanGFX says so itself, in the setup of an AMOLED board (src/lgfx_user/Lilygo_T_Display_S3_AMOLED.hpp): without the frame buffer most of its drawing functions go wrong on odd coordinates, and that mode is for LovyanGFX as a plain display driver, under LVGL or for frames of a camera, where the rectangles can be made even beforehand.

The second is to draw the widened window again, by a compositor that knows what is on the screen. LVGL can: it keeps its widgets, and any rectangle of the screen can be drawn anew from them, so a program widens the area to be redrawn (LV_EVENT_INVALIDATE_AREA) and LVGL renders it into a buffer of a few rows. A program that knows its whole scene can go further and send every frame in bands. PopkaStudio (<https://github.com/PopaSpinka/PopkaStudio>), an editor of watch faces for such boards, does that: its engine draws a band of rows into a buffer in internal memory, sends it and draws the next while it goes. When I tried the same on this board, three buffers of 16 rows, 45 KB, sent a whole frame in 11.5 ms, with no frame in PSRAM at all. This way needs the least memory and is the fastest. It does not fit a general-purpose library of drawing calls: a call puts its pixels and forgets them, nothing is kept from which the neighbouring pixels or the next band could be drawn again, and the program would have to be written around the compositor.

The third is to keep a copy of the whole picture, and that is what [DGX](https://github.com/jef-sure/esp32-component-dgx) does: 434 KB in PSRAM for 466x466. Drawing goes into the copy, and what has changed is sent from it, widened to whole pairs of columns and rows; the pixels added by widening are already there. LovyanGFX has the same as an option, Panel_AMOLED_Framebuffer. The copy gives two more things. Nothing reads the picture back from this panel over QSPI: the readRect of LovyanGFX's Panel_AMOLED is empty, and esp_lcd has no read at all. In the copy a pixel can be read back, so soft edges mix with what is under them. And the copy holds every frame whole, which the next part needs. What it costs besides the memory is the last part.

### Where the tear comes from

![](4015621797842249192.png)

*The rows of the panel against time. Gray: the panel reading its memory, once every 16.7 ms. Color: DGX writing a frame*

The bus ran at 40 MHz, the clock of the vendor's code, which I had taken without trying more. A frame of the whole screen took 22.4 ms on the wire, and the panel reads its memory every 16.7 ms. When the two meet, the rows on one side of the meeting point are new and on the other side old. Anything that moves breaks at that row: the part above it is from one frame, the part below from another. That is a tear.

The panel has a TE line, which gives a pulse before each scan. The first thing I tried was to start each frame on that pulse. The tear did not go away. It stopped jumping about and stayed in one place.

That was the clue. [DGX](https://github.com/jef-sure/esp32-component-dgx) sent the rows from the top of the picture down. The panel scans its memory from address 0, and on this board the panel is mounted so that address 0 is the bottom row. The writing and the reading started together from opposite ends, and met every time at the same rows.

So [DGX](https://github.com/jef-sure/esp32-component-dgx) sends the rows from the last to the first. Now both run the same way, and the writing has to stay behind one scan and ahead of the next. That is easier than it sounds: a frame may take longer than a scan. One of 22.4 ms fits, if it starts within about 10 ms of the pulse: the scan it follows is ahead of it all the way, and the next one starts 16.7 ms later and has not caught up with it when it ends.

The start has to be right for every rectangle, not only for the whole screen. [DGX](https://github.com/jef-sure/esp32-component-dgx) measures the period of the TE line and the speed of the bus, and works out from the rows of the rectangle when it may start. A small one can often go at once. The longest wait is one scan.

I had one thing wrong in that calculation for a while. I took it that the scan is spread over the whole 16.7 ms. It is not: between two scans there is a pause, as long as the TE pulse, 0.55 ms. The rows are passed a little faster than I reckoned, and a frame started at the last allowed moment could still tear near the end, by up to 0.27 ms. The length of the pulse is measured now too.

Together, the copy and the memory of the panel work as two frame buffers. The program draws into the copy while the panel shows its own memory, and a frame goes from one to the other only behind the scan. At 40 MHz the whole screen sent frame after frame went at 20 frames a second this way, against 21 without waiting for the scan, and a rectangle of 340x340 kept its 40.

### 80 MHz

All of the above was worked out at 40 MHz. When I finally tried more, the panel of my board drew right at 80 MHz. A whole frame takes 11.7 ms then, less than a scan, and a test that redraws the whole screen every frame, bars moving across it, goes at 60 frames a second without a tear, three times the 20 of 40 MHz.

The set-up of the panel went right at 80 MHz too. Still, 40 MHz is the clock of the vendor's code, and PopkaStudio sets the panel up at 40 and sends the pixels at 80, from two devices on the same bus (halo_display.cpp in its port for this kind of watch). So [DGX](https://github.com/jef-sure/esp32-component-dgx) got a new option: separate bus clocks for commands and for pixels, on this panel the commands at 40 MHz and the pixels at 80. The bus stays one device: it changes its clock between two transfers, and the measured time of a frame did not change.

### Then Wi-Fi

Next I made the board an access point that sends 12 to 26 Mbit/s while it draws, and the same bars went at 30 frames a second. Drawing a frame took 4.6 ms instead of 1.8, and sending it 26.7 instead of 12.4.

The first suspect was the DMA of the SPI bus: if it does not get its data in time, the transfer is spoiled. I counted. In 12 seconds not one of 42,000 pieces was late. The second was the processor, but Wi-Fi was already running on core 0 and the drawing on core 1.

What the two cores do share is the way to memory. The flash and the octal PSRAM of an ESP32-S3 share one bus. The code of Wi-Fi is large and runs from flash, and each time a piece of it is not in the cache, it is fetched over that bus. The picture is in PSRAM. Before [DGX](https://github.com/jef-sure/esp32-component-dgx) can send its rows, it copies them from there into small buffers in internal memory, and the copying waited for the flash. The DMA was never late because it read those buffers; they were just filled late. That is how I explain it, and the settings below agree.

So what helps is whatever takes traffic off that bus, and these are settings of ESP-IDF, not of [DGX](https://github.com/jef-sure/esp32-component-dgx).

The bars over the whole screen at 80 MHz without tearing, first without Wi-Fi, then with Wi-Fi busy and one setting changed at a time. Built with ESP-IDF 6.1. The columns: the time to draw a frame and to send it, in ms, the wait for the scan not counted, and the frames a second.

| Setting | Draw | Send | Frames a second |
| --- | --- | --- | --- |
| No Wi-Fi, the defaults | 1.8 | 12.4 | 60 |
| The defaults | 4.6 | 26.7 | 30 |
| The TCP/IP task kept on core 0 | 4.5 | 25.4 | 30 |
| Flash in QIO mode | 3.0 to 3.3 | 17 to 18 | 46 to 49 |
| Code run from PSRAM, CONFIG_SPIRAM_XIP_FROM_PSRAM | 2.3 | 13.6 | 60 |
| Caches of 32 KB for code and 64 KB for data | 1.6 | 13.5 | 60 |
| QIO, code from PSRAM and the larger caches | 1.4 | 12.8 | 60 |

Flash in QIO mode sends its data on four lines instead of two, so each fetch holds the bus for a shorter time. It costs nothing, if the flash chip of the board can do it. Code run from PSRAM leaves the flash alone altogether and takes as much PSRAM as the program has code and constants. The larger caches take 48 KB of internal memory. Any one of the last three is enough.

One more setting is free. CONFIG_ESP32S3_DATA_CACHE_LINE_64B makes the lines of the data cache twice as long, which helps where the drawing itself is the slow part. A picture of fourteen upright bars, where each frame took 11.6 ms to draw in PSRAM, took 9.1 ms with it, and went at 45 frames a second instead of 40. That was without Wi-Fi.

### In a program

The bus at 80 MHz with the set-up at 40, and frames without a tear, which are one option of the driver with the pin of the TE line:

```
const dgx_spi_options_t bus_options = {.init_hz = 40 * 1000 * 1000};
dgx_bus_protocols_t *bus = dgx_qspi_init_with(SPI2_HOST, SPI_DMA_CH_AUTO, GPIO_NUM_12, GPIO_NUM_13, GPIO_NUM_14, GPIO_NUM_15,
                                              GPIO_NUM_11 /* sclk */, GPIO_NUM_10 /* cs */, 80 * 1000 * 1000, 0, &bus_options);
const dgx_co5300_options_t options = {.tear_free = true, .te = GPIO_NUM_9};
dgx_screen_t *scr = dgx_co5300_init_with(bus, GPIO_NUM_8, 16, DgxScreenRGB, DGX_CO5300_466X466, &options);
```

The panel, its windows, the other panels of the CO5300 and all the settings are described here: <https://github.com/jef-sure/esp32-component-dgx/blob/main/docs/panels-en.md>.
