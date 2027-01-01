# The Juku kit: his ten rules, drawn

Scope: every product's screens, either stack. Open when: a screen is designed, built or reviewed, or a design brief is written.

**This is the default look of every product** (his words, 31 December 2026: *"Yes, make the ten rules the default for every product"*). He had asked of an approved screen, *"Workout what makes this image beautiful"*, then approved the first screen made that way and asked that what makes the screens beautiful be stated *"clearly now so that we can agree to update the ecosystem defaults"*. The ten rules below are the words he agreed. `library/hypersolid.md` owns how a screen gets made; this page and `library/juku-style.css` are how it looks.

It replaces the look of 4 and 5 November 2026 (words straight on the ground with no cards, gold for money and actions, spaced capitals, square corners, a serif figure) and the control picks of 12 November 2026. Every screen moves to this look, and no feature is lost on the way (`DEFAULTS.md`, *When a default changes*). A live screen changes once he has approved the new one on the preview.

## (a) The ten rules

1. **One picture leads.** Each screen has one main thing, with the answer inside it.
2. **Small words, few sizes.** Titles are 25, sections 18, names 16 and the rest 12 to 14. Weight and grey show importance, not size.
3. **Space does the dividing.** Things that belong together nearly touch. Groups sit about 28 apart.
4. **Colour always means something.** Everything else is black, white or grey. Turquoise means free. What you can tap is turquoise in dark and **blue in light**, the strong button there too (his pick, below). Gold means it needs you, red means late.
5. **Depth comes from light.** Each layer is slightly lighter, the main picture glows softly, and the page behind blurs.
6. **One strong button.** Other actions are coloured words.
7. **Everything lines up.** Same margins, same icon tiles, answers down the right.
8. **Few words.** A name, then one quiet line. If a screen needs explaining, redraw it.
9. **One job per screen.** Detail opens when you tap, and nothing gets squashed to fit.
10. **Easy for everyone.** Tap areas stay thumb-sized, grey words stay readable, and light mode gets the same care as dark.

Agreed with them: money is plain ink, never gold. Solid 3D icons are for choosing a thing (a garment, a product); simple line icons are for getting around. The assistant has one icon and no other, on every screen (`library/voice-native.md`, *One sign*).

## (b) The parts

Every value is in `library/juku-style.css`; a screen uses no size, gap or timing that is not. Colours come in dark, the default, and light (`data-theme="light"` or `data-look="light"`).

**The tap colour** is `--j-tap-ink`: turquoise `#3DF2DC` in dark, blue `#1D53DB` in light. Light mode is his picture of 26 December 2026 (*"Adopt this light mode colour theme as our default light mode and save it to our ecosystem we defaults"*), picked on 1 January 2027 from two drawn side by side: *"The blue button colour is best save to our defaults."* Free stays turquoise in both (`--j-turq`). A screen with a colour of its own for what can be tapped takes this one.

| Part | What it looks like | Class |
|---|---|---|
| Ground | `#000`, light `#F3F3F9`; 14px words, figures all one width | `.j-page` `.j-screen` |
| Words | ink `#FFFDF7`, then two greys, `#D2CEC2` and `#ABA698`; light `#01040A`, `#444751`, `#5D5D66` | `.j-name` `.j-note` |
| Title | 25px, with one quiet line of 13px 4px under it | `.j-head` `.j-title` |
| Picture | the screen's one main thing, a ring, a day, a photo; the same shape blurred 13px behind it is its glow | `.j-picture` `.j-glow` |
| Answer | inside the picture: 40px figure, 12px words | `.j-answer` |
| Key | a dot of 8px and a word for each colour the picture uses | `.j-key` |
| Figures | up to three under the picture, 18px over 13px; tapping one turns the picture to it | `.j-stats` `.j-stat` |
| Section | 28px above, an 18px heading, its action a coloured word on the right | `.j-section` `.j-section-head` |
| Card | a group of rows on a slightly lighter layer, `#141414` in dark and `#FBFBFD` in light, 22px corners, no lines between rows | `.j-card` |
| Row | 66px tall: icon tile, name with one quiet line, answer on the right | `.j-row` `.j-value` |
| Icon tile | 42px, 14px corners, its colour faint behind it | `.j-tile` |
| Icon to go somewhere | 44px, 15px corners, a 12px word under it | `.j-gos` `.j-go` |
| Strong button | one a screen: solid, 50px tall, 16px corners; near-white in dark, blue `#1D53DB` in light | `.j-btn` |
| Other action | a word in the tap colour, 44px to tap; red for a stop | `.j-act` |
| Choice | 44px tall; the chosen one has an edge in the tap colour | `.j-choices` `.j-choice` |
| Switch between views | one bar, the chosen part lighter | `.j-seg` |
| Typed box | 50px tall, 16px words, an edge you can see; the tap colour while typing | `.j-field` `.j-label` |
| Bar | 9px, the measured part in its colour | `.j-bar` |
| Bottom bar | one slim row of 60px, five at most; the open one's icon is in the tap colour; down the left side from 900px wide | `.j-nav` |
| Sheet | rises over the page in 500ms `cubic-bezier(.22,1,.36,1)`, 30px corners | `.j-sheet` `.j-scrim` |
| Page behind | blurred 14px, shrunk to .86, dimmed to .3, and `inert`; the three `--j-void-` values | `.j-level` |
| Nothing here yet | an 18px line and one quiet line, the way to start under it | `.j-empty` |

**Colours for kinds.** Where a picture shows several kinds of thing, each takes one of the seven `--j-kind-` colours, the same one on every screen, and the picture has a key. They are never used without one. `--j-kind-3` sits close to gold, so take it last, and never where something in the same picture needs someone.

**A product's own colour** is one he approved by picture, dated in its constitution, and mapped onto the kit's tokens. Everything else is shared.

**A part the kit lacks** is drawn in these values and rules, shown to him on the working preview, and added here once he approves it.

## (c) Always and never

**Always**
- Say late, needs you and done in words or an icon too; colour is never the only sign.
- Keep every target at least 44px, and grey words at least 4.5 to 1 on what is behind them, in both looks.
- Put a unit straight after its figure, smaller. Money is exact, and right-aligned in a list.
- Back and Home are icons with no words, their names spoken to a screen reader; keep what was typed and where they were.
- Use real buttons and fields under every drawing, so a keyboard and a screen reader reach all of it. With reduced motion the screen just changes.
- Give a wide window its own arrangement: the picture stays in sight beside its detail.
- Keep an explanation someone may want behind an (i), never standing on the screen.

**Never**
- Two main pictures, or two solid buttons, on one screen.
- Words under 12px, a size outside the list, or everything bold.
- Lines between rows, a box inside a box, or spacing tightened to fit more in.
- Gold for money or for a thing to tap; a colour because it looks nice.
- A glow on anything but the main picture.
- A feature dropped to make a screen calmer: it moves one tap deeper.

## (d) How a new screen is made from this

1. Load `library/juku-style.css` from this repository at a pinned commit, never an edited copy. Put `.j-page` on the body and `.j-screen` on the root.
2. From the map, name the screen's one job and its one answer. Choose the picture that shows that answer.
3. Under it put, at most, the key, three figures and the next few rows. Everything else is one tap deeper.
4. Build with the classes above. Draw the desktop arrangement (`.j-columns`) and light at the same time as phone and dark.
5. Tapping a part opens its level or sheet: give the page behind `.is-behind` and `inert`, and undo both on Back.
6. Fill it with real names and the longest real words, then look at it beside the approved screen.

## (e) Self-check: ten yeses

Look at the screen for three seconds.

1. Is there one main thing, and is the answer in it?
2. Are there only the kit's sizes, with nothing under 12?
3. With every line removed, could you still see the groups?
4. Can you say what each colour means?
5. Is the page behind blurred, and is only the main picture glowing?
6. Is there at most one solid button?
7. Do the icons, names and answers each share one edge?
8. Could any word go without losing sense?
9. Is it one job, with nothing squashed?
10. Does it work in light, at 360px wide, by thumb, by keyboard and with large text?

**What a machine holds.** `product-reads/style-lock.py build <paths>` names any words under 12px. Everything else is judged by looking.
