# Deny Everything: The Cat on the Keyboard

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-cat-on-keyboard&utm_content=bounty)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/arsalive-dot/deny-everything-cat-on-keyboard/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-cat-on-keyboard&utm_content=rank)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/arsalive-dot/deny-everything-cat-on-keyboard/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-cat-on-keyboard&utm_content=reward)

An entry for the [make.fun](https://make.fun) bounty
"Deny Everything: The Cat on the Keyboard".

`main.py` is a pure-stdlib Python program (no dependencies) that draws one
1024x1024 PNG to `/output/entry.png`: an orange tabby sprawled across a
keyboard, caught mid-crime. One paw is raised in a "wasn't me" stop
gesture, the other is still planted on a glowing red key, gibberish glows
on the monitor behind it, a red SENT! stamp seals the evidence, and a
sticky note on the screen corner carries the whole defence: NOT ME!

The picture is drawn from scratch with a small scanline rasteriser
(ellipses, polygons, thick lines, a stroke font for the gibberish) and a
hand-rolled PNG encoder, so every run produces byte-identical output.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024, ~36 KB)
```

## License

MIT — see [LICENSE](LICENSE).
