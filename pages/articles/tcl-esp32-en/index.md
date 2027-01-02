---
description: "A dialect of Tcl for the ESP32: why a graphics library needed a language, how the interpreter works, and what a flip clock written in Tcl costs next to the same clock in C."
---

# I Dug It Up, and Now It's on Fire: Tcl on the ESP32

*Translated from the Russian original, first published on [Habr](https://habr.com/ru/articles/1127616/).*

Tcl is a programming language from the '90s. I remember it from my school days as a UNIX shell; later I used Tcl/Tk for user interfaces. Tk made a very strong impression on me: with it you could put together a graphical interface quickly and with hardly any effort. Unfortunately, Tcl is as slow as it is easy to learn. In the end, many other languages simply took Tk for themselves. I used it as Perl/Tk, and there are versions for Python (Tkinter), Ruby, R, Haskell, Go, and others. Tcl itself retreated into narrow niches for a long time. Things started moving again in 2024 with the release of Tcl 9.0, but I don't run in those circles, so I can't tell you much about it.

I develop my own [graphics library for the ESP32](https://components.espressif.com/components/jef-sure/dgx), and my [game engine](https://components.espressif.com/components/jef-sure/dgx-ge) is built on it. At first the engine described actions, movements, interactions, and everything else in a scripting language of its own, which said how long to show each frame of each movement. My test case is Prince of Persia (1989), in its SDLPoP reimplementation. On the one hand, I had moved a lot from C into scripts; on the other, there was still plenty of code specific to Prince. I began to worry that the scripting language would grow into a programming language, and that, having evolved rather than been designed, it would make a bad general-purpose one.

That was the first reason. The second was that writing a GUI in C is still the way of the warrior. What if I used Tk instead? It turned out that the way my library lays out widgets and talks to them was already a very good fit for the Tk style. Hmm...

The third was where the first two meet. If there was going to be a programming language anyway, and one with Tk graphics at that, why invent my own? It would have been a long road before IDEs and AI agents knew it. The alternatives were Lua and MicroPython. Lua gets Tk only by way of that same Tcl interpreter, and I didn't expect much speed from MicroPython. If work that used to be done in C was going to move into scripts, the scripts had better be efficient. And writing a Tcl parser of my own didn't look hard at all... There are tiny implementations in 500 to 600 lines of C, such as Picol and partcl. For the ESP32 I found only tinyTcl, a rework of that same partcl, abandoned back in 2022. It has next to no commands: variables, procedures, `if`, `while`, arithmetic, and I/O. It doesn't even have lists. I considered porting Jim Tcl, but like the other full-size implementations of Tcl, it is meant for real operating systems, POSIX or Windows. Port 17,000 lines of code, cutting out what I don't need, adapting what I do... It is mostly under a BSD license: I could release my own part under MIT, but the Jim code would have to keep its BSD terms.

So I decided to start from scratch. After all, a parser isn't hard to write, is it? Then an ahead-of-time compiler and a virtual machine. Then figure out what's awkward, what's missing, what to optimize... This article is about the dialect of Tcl that came out of it.

## Why a clock needs a script

Let's take an example. In my [previous article](https://habr.com/ru/articles/1122220/) (in Russian) I drew a flip clock on a Cheap Yellow Display, like the one on my first smartphone. All the drawing was done in C back then. Now the same clock runs on Tcl, and the flap falling on the screen is drawn by a script. What's the point? It's a proving ground for graphics, and for user interfaces that could be written entirely as scripts. That makes it much easier, for example, to deliver new interfaces to finished devices.

And a clock is a good test. It has the time, a network, a button, and an animation in which every frame has to be computed and drawn within a few tens of milliseconds. The first time around, I translated the C program into Tcl almost word for word. Then I rewrote it, this time in more idiomatic Tcl.

Another fair question: why put an interpreter inside a graphics library? It so happens that I rarely do anything without graphics, so [DGX](https://github.com/jef-sure/esp32-component-dgx) is in almost all of my projects. Neither part requires the other: you can build the graphics without Tcl, or Tcl without the graphics. Keeping them in one component means their versions can't drift apart.

## How it compares

I wrote fourteen small benchmark programs in Tcl, Lua, and Python: sorting, a maze, parsing GPS sentences, plasma, and so on. On an ESP32, a Tcl program takes on average 64% of the time of the same program in Lua 5.5.1, while MicroPython 1.29.0 takes 4.3 times as long as Tcl. Tcl's lead is biggest where a single command computes a whole array of numbers: fire, plasma, the Game of Life, sound processing. Without those four programs the figure is 92%, so the two languages run nearly neck and neck. Heapsort, the maze, the queens, and the bouncing balls are faster in Lua. Lua takes up about half as much flash, but a Tcl program needs on average a third as much RAM, and on an ESP32, RAM is usually the first to run out. All the programs and numbers are [in the docs](../../dgx/benchmarks-en.md#tcl-beside-lua).

My Tcl interpreter is open source and ready to use: the language is part of the [DGX](https://components.espressif.com/components/jef-sure/dgx) component, and [DGX Tcl Extra](https://components.espressif.com/components/jef-sure/dgx-tcl-extra) adds I2C, Wi-Fi, MQTT, and more. Both install from the Espressif component registry.

## What Tcl looks like

If you've never seen Tcl, nearly all of its syntax fits into four lines:

```tcl
set x 7                    ;# a command and its words, separated by spaces
puts "x = $x"              ;# $x is the value of a variable
set y [expr {$x * 2}]      ;# [...] is the result of another command
set z {as is: $x [y]}      ;# {...} is text with nothing substituted
```

Everything else is a command, even `if` and `while`. Commands receive strings. The main rule of Tcl is that "everything is a string": a command gets its arguments and decides for itself what to make of them. Twelve rules describe the entire syntax, and you can be writing programs within minutes. Thanks to its age, the language is well known to AI models. I've even come across a theory that Tcl suits them particularly well and that they're very good at writing it.

The compiler turns a script into bytecode when the firmware is built. The bytecode runs straight from flash, and RAM holds only the values the script is working with. I put a great deal of effort into using RAM sparingly. The entire clock module is about 12 KB, and it goes into flash with the rest of the firmware.

The second distinctive feature is pauses. `after 100` (sleep for 100 milliseconds) stops only the script that called it. The rest of the program keeps running in the meantime, and so do the other scripts.

I also added the things I had been missing: structures, constants, enumerations, paths into nested structures, and `$(...)` as shorthand for `[expr {...}]`.

## What was missing

The word-for-word version of the clock showed where Tcl gets awkward. A card sits in a list; it has fields, and one of those fields is a list of flaps. To remove a single flap, you have to take the card out of the list, change it, and put it back:

```tcl
set c [lindex $cards $i]               ;# take the card by its index
set c(flaps) [lrange $c(flaps) 1 end]  ;# store the list without its first element in the field
lset cards $i $c                       ;# put the card back into the list of cards
```

For one thing, that's two extra steps just to reach the element you want. For another, forget the last line and your changes are gone, and nobody will tell you. This is the spot that gave the dialect its paths. They read and change a value right where it is, no matter how deep it lies:

```tcl
set cards($card_index.flaps.$t.start_time) $next
```

Only afterward did I find [TIP 764](https://core.tcl-lang.org/tips/doc/trunk/tip/764.md), a proposal for Tcl itself. Its author has the very same complaint (take it out, change it, put it back) and proposes almost the same paths. But in regular Tcl the parentheses are taken by arrays, so there, paths work only on variables with a declared type, and a whole type system comes along with them. I read a month's worth of their chat, and it looks as if the community finds this too sharp a departure from the language, so the proposal is unlikely to be accepted as it stands. My dialect has no arrays, the parentheses are free, and I took advantage of that.

I left arrays out because I saw no need for them: a Tcl array is much like a hash table, and `dict` already does that job. What I have instead is the vector, a packed set of values of one numeric type, in one or two dimensions. The parentheses went to structures, lists, and vectors. A vector can be indexed only by numbers. But when you need to go through a field of a structure and on into the data nested inside it, a path is just the thing.

In the second version of the clock, the flap itself took center stage. It's a structure, `struct flap_t`. A flap has a face, say "41", and a back, "42". It has the time when it will start to fall, and an image of whichever half is showing at the moment. A card has the number lying on it and a list of flaps.

The angle of a flap depends only on the time since it began to fall. The physics is the same as in the previous article, but the code shows the other additions nicely:

```tcl
proc flap_angle {f now} {
    set since [elapsed_ms $now $f(start_time)]
    set fall $($f(rush) ? $RUSH_FALL_MS : $FALL_MS);
    if {$since < $fall} {
        set t $($since / $fall)
        return $(180.0 * $t * $t)
    }
    if {$f(rush) || $since >= $fall + $BOUNCE_MS} {
        return -1.0
    }
    expr {180.0 - $BOUNCE_DEG * sin($M_PI * ($since - $fall) / $BOUNCE_MS)}
}
```

`$f(rush)` is a field of a structure. `$(180.0 * $t * $t)` means the same as `[expr {180.0 * $t * $t}]`, the long form you can see in the last line. `FALL_MS` and the other names in capitals are constants. In regular Tcl they would be global variables, and the procedure would have to declare each of them with `global`. Here the compiler puts the number in place of the name, and a constant takes up no RAM at all.

To get from "00" to "42", the script puts 42 flaps into the list with start times in the future, each 120 ms after the one before. Then, on every frame, it goes down the list: who's still waiting, who's in the air, who has landed. A flap that has landed is taken off the list, and its image disappears with it. There's no need to free the image: as soon as nothing refers to it, its memory is given back. The interpreter has no garbage collector that might wake up in the middle of an animation.

## A parser isn't hard to write, is it?

The parser really is simple: 682 lines of C, comments included. The compiler behind it is about 11,000 lines, and the virtual machine another 14,500, not counting the commands themselves. The virtual machine is stack-based, which may not be as fashionable as a register machine, but it keeps the bytecode small. The most frequent operations are fused together, which adds speed and lets it keep up with Lua and even pull ahead. The hardest thing to track down is the fight for the cache, when the hot code doesn't fit and the chip keeps rereading pieces that ought to have stayed there. It also makes speed hard to judge: sometimes code becomes noticeably slower without a single change. Take those same paths. Reading `$cards($i.x)` on an ESP32 took 18.7 µs while the linker was placing the functions wherever it pleased. Once I had gathered them side by side, it took 2.7 µs. Same code, and almost a sevenfold difference.

The compiler runs on the computer when the firmware is built, and most mistakes never make it to the board. Here's what it says if, in the clock, you misspell a drawing command, one of its options, and the name of a variable (I've shortened the lists in the first two messages):

```
main/flip_clock.tcl:242: unknown or ambiguous subcommand "quat": must be arc, batch, bezier, ...
main/flip_clock.tcl:245: bad option "-bilinaer": must be -lut, -transparent, -soft, -bilinear, ...
main/flip_clock.tcl:108: warning: no value is given to the variable "angel" in this procedure; did you mean "angle"?
```

The first two stop the build; the third is a warning. A typo in a field name or a forgotten procedure argument still gets past the compiler, and you find out about it on the board:

```
can't read "f(rash)": no such field in struct
```

And there's one mistake nobody will catch, because as far as the language is concerned, everything is fine. I wrote `$($ready ? $text : "00")`, and the card showed "8" instead of "08". An expression turns anything that looks like a number into a number, so text calls for a plain old `if`.

I based the dialect on the syntax of Tcl 8.6, but decided from the start that I would sacrifice compatibility wherever, in my opinion, an efficient architecture demanded it. [All the differences are listed in the docs](../../dgx/tcl-reference-en.md#differences-from-tcl-86). Integers are 32 bits wide and fractions are `float`, because those are what the ESP32 handles fast. There are no namespaces. There are classes. `int64_t` is a separate type, so that performance never slips away unnoticed. And there's a [component](https://components.espressif.com/components/jef-sure/dgx-tcl-extra) that adds peripherals, networking, and protocols.

## What it costs

Here are three versions of the clock on the same CYD (an ESP32 at 240 MHz, an ILI9341 on SPI at 40 MHz), built with `-O2`. In both Tcl versions the interpreter's code sits in IRAM, the fast memory for code. It takes up about 50 KB there, and a frame is drawn roughly 10% faster than when the code runs from flash (the `DGX_TCL_IN_IRAM` option). After power-on the clock catches up to 23:48, and then the minute changes once:

|  | C | Tcl, word for word | Tcl, rewritten |
| --- | --- | --- | --- |
| One frame while the minute changes, ms | 15.6 | 20.4 | 24.9 |
| Frames per second while the minute changes | 62 | 46 | 38 |
| Catching up to 23:48, s | 9.2 | 9.7 | 6.3 |
| Lowest free memory, KB | 35 | 23 | 89 |
| Firmware size, KB | 1142 | 1401 | 1378 |

The gap between the first two columns isn't all the language's doing: the Tcl version dithers its brightness gradients, and the C original did not. If the C version calls the same drawing functions, a frame takes 17.6 ms. That leaves 2.8 ms per frame, or 16%, and that is the price of the language. While the clock is catching up, the price averages 18%, and with four flaps in the air it reaches 26%. By the way, attentive readers who look back at the previous article will find different drawing times for DGX there. The library has been optimized since.

The third version is slower still, but the language has almost nothing to do with it. Before, memory held images of entire cards. Now only the flaps in flight have images, 9 KB each, and the still card beneath them is drawn anew on every frame, digits and all. That takes about 9 ms. In return there's far more free memory, and 38 frames per second is plenty for a clock. It catches up with the time faster because the flaps start on schedule and don't wait for one another.

My biggest speedup didn't come from the language. At first the new version drew both cards on every frame, even though only one of them moves when the minute changes. Fixing that, together with choosing a better buffer format, cut the time between frames from 47 ms to 26.

In flash, the interpreter takes up about 240 KB with the commands the clock needs. For a board with 4 MB of flash, that's acceptable. Boards with the newer ESP32-S3, ESP32-S31, and ESP32-P4 often have 8 to 16 MB.

## What came of it

Now back to where it all started.

**The game engine.** It no longer has any languages of its own. The movements of the actors, the rules of the maps, and the dialogue are all written in Tcl, and there's still a converter for the old scripts.

**The user interface.** You can write a page of widgets with Tk-style commands. Here's the row with the switch from a thermostat:

```tcl
row -gap 4 -height 40 {
    label .state -style text -text [heating] -rest -stretch
    label -text Heat -width 44 -stretch
    checkbutton -variable heat -width 72 -height 40
}
```

<figure markdown="span">
  ![A thermostat in Tcl](../tcl-esp32-ru/thermostat.png)
  <figcaption>A thermostat in Tcl</figcaption>
</figure>

The whole thermostat, logic included, is a single script. You'll find it [in the DGX-UI docs](https://github.com/jef-sure/esp32-component-dgx-ui/blob/main/docs/en/tk.md).

**Finished devices.** In the clock, the script is baked into the firmware, and changing it means rebuilding. It doesn't have to be that way. In the [tcl_panel](../../dgx/examples/tcl_panel/index.md) example you flash the firmware once, and the script lives in a separate flash partition along with its fonts and images. A new one can arrive on an SD card: pop it in, reboot, done. And in [tcl_console](../../dgx/examples/tcl_console/index.md) the compiler runs on the board itself: you type a command into the serial port and see the result right away.

The heavy lifting is still done in C: pixels, anti-aliasing, sending data to the display. The script decides what to draw and when. The interface to C is very light and simple. As long as that's where the border runs, the difference in speed is measured in milliseconds. I wouldn't compute every pixel in an ordinary Tcl loop. Virtual screens, however, can offer their pixels as a two-dimensional vector, which a single command can process as a whole. You can, for example, set the digits 2027 on fire:

```tcl
set digits [dgx vscreen new 160 120 -bits 8]
dgx text draw $digits 0 95 "2027" -font &font_digits -color 0xffffff -field 160 -align center
set fuel  [dgx vscreen pixels $digits]
set noise [vector new uint8 {160 120}]
set old   [dgx vscreen new 160 120 -bits 8]
set new   [dgx vscreen new 160 120 -bits 8]
set flame [dgx lut new {0 0x000000 60 0x901000 130 0xff7000 200 0xffd040 255 0xffffff}]

while 1 {
    set now  [dgx vscreen pixels $old]
    set next [dgx vscreen pixels $new]
    vector fill $noise 0 -random 255
    vector for $next {x y} {max($noise($x,$y) > 180 ? $fuel($x,$y) : 0,
        ($now($x-1,$y+1) + $now($x,$y+1) + $now($x+1,$y+1) + $now($x,$y+2)) / 4 - ($noise($x,$y) & 15))}
    dgx vscreen copy $new &screen 0 0 -lut $flame -scale 2
    lassign [list $new $old] old new
    after 1
}
```

The digits are drawn by the ordinary `dgx text draw` command. `dgx vscreen pixels` hands over the pixels of a screen as a vector: the same memory, not a copy. Then `vector for` computes the entire frame from a single formula. Each pixel takes the average of four neighbors below it in the previous frame and cools down a little, while inside the digits random pixels keep flaring up anew.

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/fXYtXOX9jd0" title="The digits 2027 on fire" allowfullscreen></iframe></div>

This was rendered on a computer. I could have filmed it on the board, but it's hard to explain to a smartphone how to shoot something like this properly. The rendering is the work of the DGX code itself, so it's entirely authentic.

On the CYD, the formula takes 10.7 ms for all 19,200 pixels. The random numbers take another 4.5 ms, and sending the full screen to the display takes 32.6 ms, which works out to 20 frames per second. An ordinary Tcl loop is much slower: it needs 1.7 ms to evaluate a simple expression for a thousand numbers, and `vector for` needs 0.22 ms.

## The code

The complete clock is in the [tcl_flip_clock](https://github.com/jef-sure/esp32-component-dgx/tree/main/examples/tcl_flip_clock) example: the script itself, a small C program that runs it, and a settings page.

The interpreter is part of [DGX](https://components.espressif.com/components/jef-sure/dgx) and is described in the [Tcl documentation](../../dgx/tcl-en.md). To try the language without a display, start with [tcl_hello](../../dgx/examples/tcl_hello/index.md), which blinks an LED and listens for a button.

`jef-sure` is my username on GitHub and in the ESP Component Registry, and I wrote DGX and the other components published under that name. Their documentation, my projects, and my articles are all gathered on [this site](../../index.md).

<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/EpLHB7ydl8c" title="The flip clock in Tcl, close up" allowfullscreen></iframe></div>

<figure markdown="span">
  ![The flip clock on a CYD](../tcl-esp32-ru/flip-clock-cyd.jpg)
  <figcaption>The clock on a CYD</figcaption>
</figure>
