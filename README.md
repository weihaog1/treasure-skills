# treasure-skills

A curated collection of battle-tested Claude Code skills, each distilled
from real production work and organized one folder per skill.

## Skills

### [pptx-master](pptx-master/)

Build .pptx decks that are visually flawless and brand-exact: deterministic
python-pptx generators, a shared brand module with measured text fitting
that refuses to overflow or shrink below the size floor, and a mandatory
render-inspect-fix loop that only ends after two consecutive clean passes
(a zero-defect full visual read, then a pixel-identical no-change
regeneration). Distilled from a four-deck production engagement; ships with
a parallel-safe renderer, a mechanical brand audit, and a pixel-diff
certifier, plus a gotchas file covering the rendering traps that cost real
debugging time.

**Requires:** the [ppt-master](https://github.com/hugohe3/ppt-master) skill
as its companion generator, plus `python-pptx`, `Pillow`, LibreOffice
(`soffice`), and `pdftoppm`.

## Installing a skill

Copy the skill's folder into your skills directory:

```bash
git clone https://github.com/weihaog1/treasure-skills.git
cp -r treasure-skills/pptx-master ~/.claude/skills/
```

Then start a new Claude Code session; the skill is picked up automatically.
