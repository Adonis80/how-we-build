# HyperSolid: the Juku style

Scope: every product's screens, either stack. Open when: a screen is designed, built or reviewed, or a design brief is written.

HyperSolid's look, drawn: `library/hypersolid.md` owns how a screen looks and stays the only front-end guide (his ruling, 8 October 2026; `check.sh` 2b), this page being its drawing by his ruling of 5 November below, and this page and its stylesheet, `library/juku-style.css`, are that look (the kit). The one look for every screen in every product: his ask of 4 November 2026 that the formula screen's look be saved and *"easily replicated across the entire Juku OS ecosystem"* (`Hemz-OS` `evidence/2026-11-04-chairman-design-words.md`), and his ruling of 5 November that the look be codified, every element, as a light instruction any designer can match ([#363](https://github.com/Adonis80/how-we-build/issues/363#issuecomment-6657017181)).

**Approved by him, 5 November 2026, 12:05: *"Kit matches"*** ([#363](https://github.com/Adonis80/how-we-build/issues/363#issuecomment-6657545568)), after comparing the blind test, a screen built from the kit alone (https://claude.ai/artifact/CaHkEXiUmtVXKunxRmCnjm), with the approved formula screen (https://claude.ai/artifact/85YmnKiJdRTG3saj96mJKh); transition, colours, type sizes and spacing confirmed identical by machine. Taken from the formula screen he approved by picture on 4 November 2026 (`Hemz-OS` `hemz-library/design/price-calculator/2026-11-04-R2-Main.dc.html` and `-Along-the-hem.dc.html`). The draft, the blind test's source and the inventory mapping every element of those screens to a kit class stand at commit `385b54b` (branch `juku-style-kit-draft`), cited as history; the mapping itself survives in the stylesheet's bracketed source names. His approval covers what those screens show (decision 0024): where these words and the screens differ, the screens win, and the difference is corrected here; a session that cannot open them (they are in private `Hemz-OS`) raises the difference here as an issue for one that can.

Every value is in `library/juku-style.css`. If a value is not in that file, the screen does not use it, save a product's colours and a new part he approves by picture (below).

**Colours are each product's own** (`library/hypersolid.md`, *Palette rule*: the hues are his, the constitution's tokens are the values). The colour values in the stylesheet, and the meanings this page names (gold, turquoise, green, red), are Hemz's, from its constitution. Another product sets its own in its constitution's *Tokens*, mapped onto the kit's colour tokens (`--j-ground`, the inks, `--j-gold`, `--j-turq`, `--j-green`, `--j-red`, the lines), and reads each colour named here as its own colour for that meaning; each colour holds one meaning in its product, save a sharing he approved by picture: Hemz's gold is money and actions, as the formula screen he approved on 4 November 2026 shows (`library/hypersolid.md`, *Palette rule*). Type, spacing, lines, corners, depth and motion are shared: a product departs from them only by an exception he approved by picture, dated in its constitution (`HOW-WE-BUILD.md`, *Which rule wins*).

**What the kit does not draw yet.** It was lifted from one phone screen, so it holds the parts that screen shows, and the typed line and row of choices he picked on 12 November 2026. The desktop composition (`library/hypersolid.md`, Screen law 19 and step 4's desktop frame), charts and data spaces (*Moving charts and data spaces*), navigation tabs and overlays (Spatial layer 2; the row of choices drawn as tabs, `.j-tabs`, is drawn below), and the gaps its blind test hit (confirm before a stop, read-only for staff, text inside the (i) sheet, full-screen safe-area gutters) are drawn by HyperSolid's steps 3 to 6 as before, in the kit's values wherever they apply; save that on a product whose look is agreed, the desktop composition is built from the kit's existing classes and values with no picture round, and merges on its checks and read inside his look guide, else approved in the working preview (`library/hypersolid.md`, the steps' opening, his ruling of 5 November 2026, and *His look guide*, his ruling of 18 November 2026); one that needs a value the kit lacks takes steps 3 to 6 like any new part. A new part or value is his by picture, and is added here in the slice that builds it, so the kit grows and is never worked round. The equation is for a level that adds something up; any other level keeps the kit's rows, type, spacing and lines, without operators.

**Not covered by his approval** (decision 0024: it covers what the screens show). The stylesheet's values marked as not drawn in those screens (`--j-r-surface`, `--j-t`) and its midnight theme are not used until he approves them by picture (its light theme now is: *Light*, below); the midnight theme also gives done and measured one colour (`--j-green` and `--j-turq` both `#5FD3C4`), a clash to settle then. The rail of options (`.j-rail`, table (b)) is a new part built from his words on the Hemz OS formula screen, relayed to the CTO by the coordinator session on 23 November 2026: *"There is no attempt to group and to presents complexity factors in a beautiful way where you can scroll down or scroll sideways between beautifully spaced out options"*; like any new part it waits for his yes (*What the kit does not draw yet*), so no merged screen uses it until he gives it, and his answer is recorded here.

**His picks of 12 November 2026: *"Button B · Field B · Choice E"*** ([#408](https://github.com/Adonis80/how-we-build/pull/408#issuecomment-6823795113)), made by tapping through the live control studies (https://claude.ai/artifact/Pj5Z34NK82jpBdnQcdiPim), after he said of the approved formula screen's Done (https://claude.ai/artifact/85YmnKiJdRTG3saj96mJKh), set beside the Hemz builder's filled choice, that it *"looks cleaner without having a translucent background when selected"* (12 November 2026, to the CTO session, recorded on [#408](https://github.com/Adonis80/how-we-build/pull/408#issuecomment-6823795113)). The choice control, the typed line and the row of choices are drawn as those studies drew them, values included; for these three the studies, not the 4 November screens, are the source, and the screens' panel fill and gold fill under a selected choice are superseded. The other studies' letters are not approved. What this supersedes, for these three parts only: the 4 November screens' panel fill on a control and translucent gold under a selected one, which his approval of 5 November kept (*"Kit matches"*, `library/juku-style.md#HyperSolid: the Juku style`); authority, his picks of 12 November 2026 on #408. Every other part of that approval stands.

**Light: his order, 26 December 2026.** *"Adopt this light mode colour theme as our default light mode and save it to our ecosystem we defaults"* ([his words](https://github.com/Adonis80/Hemz-OS/issues/579#issuecomment-8083813442)), said of a picture he sent of a Hemz OS desktop screen, "Jobs & Formulas". The stylesheet's `html[data-theme="light"]` is that theme, every product's light mode save where a product's constitution holds a light he approved for it. Dark stays the theme a screen opens in; his words name the light mode and change no default between the two. He ordered the colours: the picture's side rail, boxed panels, filled choices and pictures are its layout, which this page does not adopt, so *Always / Never* below stands in Light as in Dark.

| Meaning | Token | Light | Contrast on page · panel |
|---|---|---|---|
| Page | `--j-ground` | `#F3F3F9` | |
| Panel | `--j-panel` | `#FBFBFD` | |
| Quiet strip, the (i)'s sheet | `--j-panel-2` | `#F4F4F7` | |
| Text | `--j-ink` | `#01040A` | 18.5 · 19.8 |
| Muted text: second, description, hint | `--j-mute` `--j-mute-2` `--j-ghost` | `#444751` `#54555E` `#5D5D66` | 8.3 · 8.9, 6.6 · 7.1, 5.8 · 6.3 |
| Action: back, add, chosen, focus | `--j-act` | `#1D53DB` | 5.7 · 6.1 |
| Money | `--j-gold` | `#8A5A00` | 5.3 · 5.7 |
| Hairline, decoration only | `--j-line` `--j-line-soft` | `#E8E8EA` `#F1F1F3` | 1.1 · 1.1 |
| A field's own line | `--j-line-field` | `#8A8C94` | 3.0 · 3.2 |
| Side rail, its open place, its words | `--j-rail` `--j-rail-on` `--j-rail-ink` | `#0C101B` `#3B3E47` `#FFFFFF` | words 18.9 on the rail, 10.6 on the open place |
| Chosen fill, its words; a filled chip | `--j-selected` `--j-selected-ink` `--j-act-deep` | `#D8E3FE` `#1E3A94` `#1F418D` | words 7.8 on the fill; white 9.5 on the chip |

Three things the picture does not give, and what stands instead: it has no colour for money, so gold keeps its earlier light value and means money alone in Light, the action colour being blue; its unit words (`#8F8E91`, 3.1 on the panel) are too pale to read, so a hint is the palest text; its field edges are too pale to find (1.1), so a field's line is darker. Where this page says gold for back, add, a selected choice, focus or the tabs' line, Light reads the action colour, `--j-act`, which in Dark is that same gold. The rail, chosen-fill and chip values are kept for parts the kit does not draw yet; no rule uses them, and a part that needs one goes through *What the kit does not draw yet*.

## (a) The feel

Words and figures sit straight on a near-black ground, like a private-bank statement: no cards and no boxes, and no line in the content but one faint hairline above each total and the lines a control draws (a choice's edge, the typed line, the tabs' line). Colour shows up only where it means something: gold for money and for the actions you take, the edge of what you chose or are typing in included, turquoise for what was measured, green for done, red for a stop. Everything else is warm off-white in three shades. Tapping a part makes it the whole screen. The level you came from drops back, blurred and dimmed, so you always know where you are, and the working sits low on the screen within thumb reach.

## (b) The parts

| Element | What it looks like | Class |
|---|---|---|
| Ground | `#08090a`, ink `#FFFDF7`, sans 13.5px / 1.45, tabular figures | `.j-page` `.j-screen` |
| Screen that fills the window (his word, 14 November 2026, having looked at it at three widths: *"Fill the screen to the window"*, [#424](https://github.com/Adonis80/how-we-build/pull/424#issuecomment-6869333536)) | the window's full height, its width up to 390px, centred on anything wider | `.j-screen.is-fill` |
| Top bar | 64px tall, 14px sides, 9px gaps; solid ground fading to clear below 62% | `.j-bar` |
| Back | gold 13.5px / 500, ‹ icon 18px, names the parent level, at least 44px tall | `.j-back` |
| Brand (top level only) | 9.5px / 600 capitals, .2em, `#BFB9A9` | `.j-brand` |
| Bar rule | 1px line `rgba(255,255,255,.055)` filling the gap | `.j-bar-rule` |
| (i) button | 44×44, 1px `rgba(255,255,255,.10)` border, 2px corners, icon 17px | `.j-icon-btn` |
| Done | bordered control, green text, green border at 45%; 11.5px text, 8px by 11px sides, as on the formula screen he approved on 4 and 5 November 2026, not Button B's 13.5px and 14px (his word of 14 November 2026, by picture, on [issue 423](https://github.com/Adonis80/how-we-build/issues/423): *"Done A"*) | `.j-btn .j-done` |
| Explainer (behind the (i)) | `#131417` sheet under the bar, 12.5px / 1.55 `#E0DCCE`, shadow `0 30px 50px -20px rgba(0,0,0,.95)` | `.j-info` |
| Level | padding 76px top, 14px sides, 26px bottom; scrolls without a scrollbar | `.j-level` |
| Deeper level veil | ground at 66% fading to 38% | `.j-level.is-deep` |
| Level one behind | opacity .36, blur 7px, saturate .85, scale .92, up 16px | `.is-behind-1` |
| Level two behind | opacity .18, blur 12px, saturate .7, scale .85, up 30px | `.is-behind-2` |
| Level leaving | scale 1.06, blur 3px, fades to 0 | `.is-off` |
| Crumb | 9.5px capitals, .16em, `#BFB9A9`, "THE FORMULA · MINUTES" | `.j-crumb` |
| Level title | 27px / 600, −.02em, line 1, sentence case | `.j-title` |
| Lead | 12.5px `#E0DCCE`, line 1.55: the level's sum in words | `.j-lead` |
| Equation block | a column pushed to the foot of the screen | `.j-eqn .j-foot` |
| Part row | at least 68px, 10px top and bottom, 10px gaps; flashes `rgba(255,255,255,.055)` when pressed | `.j-row` |
| Step row | at least 52px; name 13.5px, figure 16px | `.j-row .j-step` |
| Operator | × + ≥ = in a 22px column, 20px / 450 `#BFB9A9`; left empty on the first row | `.j-op` |
| Rule number | 10px / 500, .14em, `#BFB9A9`, 12px column, top-aligned | `.j-n` |
| Part name | 16px / 500, line 1.3, ink | `.j-name` |
| Name aside | "· Outer" in `#BFB9A9` | `.j-name-aside` |
| Subline | 10.5px `#BFB9A9`, 3px above | `.j-sub` |
| Row figure | 20px / 450, right, coloured by meaning; unit 12.5px; note under it 10.5px | `.j-val` `.j-val-unit` `.j-val-note` |
| Opens marker | › 15px `#9C9686`, 10px column | `.j-chev` |
| Band heading | 10px / 500 capitals, .14em, `#BFB9A9`, row 40px | `.j-band-row` `.j-band` |
| The hairline | 1px `rgba(255,255,255,.055)` above a total | `.j-sum` |
| Hero money | serif 42px, gold, −.01em, row 92px (96px on an opened level) | `.j-money` `.is-hero` |
| Total | 30px / 500, gold or turquoise; unit 12.5px / 450 | `.j-big` `.j-big-unit` |
| Total label | 9.5px capitals, .12em, `#E0DCCE`, "BEFORE VAT" | `.j-total-label` |
| Opened-level line | at least 76px, 14px top and bottom; figure 30px / 500, label 12.5px pushed right | `.j-line` `.j-fig` `.j-line-label` |
| Confirmation | green tick 16px and a 13.5px ink sentence, indented 32px | `.j-ok` |
| Add | gold 11.5px / 500 text with a + icon, no fill, indented 32px | `.j-add` `.j-add-row` |
| Choice / pick | no fill, 1px border, 2px corners, 13.5px / 500 `#E0DCCE`, 8px by 14px; full-width pick is 52px tall | `.j-btn` `.j-pick` |
| Selected choice | gold text, gold border at 50%, no fill: Button B, his pick (below) | `.j-btn.is-on` |
| Typed line | no box; 16px ink on the ground over a 1px `rgba(255,255,255,.10)` line, 48px tall; placeholder `#9C9686`; the line turns gold at 50% while it has focus, with no outline: Field B, his pick (below) | `.j-field` |
| Row of choices | tabs: 16px / 500 words 28px apart over a hairline, 12px above it; the chosen word ink, the rest `#9C9686`; a 1px gold line slides under the chosen word in 250ms: Choice E, his pick (below) | `.j-tabs` `.j-tab` |
| Rail of options (awaiting his yes, above) | a small set of options on one line the thumb swipes sideways, settling on one, 14px apart, each at most 318px wide, 44px of the next one showing at any phone width; each a choice's 1px edge and 2px corners, no fill, 18px by 14px inside: title 16px / 500 `#E0DCCE`, figure 30px / 500 coloured by meaning, effect 12.5px `#BFB9A9` on one line; the chosen one's edge gold at 50%, its title gold, Done's tick 14px at its corner; native radios, so arrows choose and a screen reader names the group by its band; only the rail scrolls sideways, never the page | `.j-rail` `.j-option` `.j-option-name` `.j-option-fig` `.j-option-line` |
| Drill-in motion | 420ms `cubic-bezier(.22,1,.36,1)` on size, fade and blur; arriving rows rise 12px over .5s, 45ms apart | `.j-level` `.j-in` |

## (c) Always / Never

**Always**
- Put content straight on the ground.
- Draw a hairline above each total and nowhere else in the content. The top bar's rule is the only other line, save the lines that are part of a control: a choice's border, the typed line's underline (`.j-field`), the tabs' hairline with its gold line (`.j-tabs`) and an option's edge (`.j-option`).
- On a level that adds something up, lay rows out as one equation, left to right: operator, name, figure, ›. Keep the operator column there even when it is empty, so the names line up.
- Push the equation to the bottom of the level (`.j-foot`), so the screen's whole height is used. The title gets the space above it, and the thumb reaches the rows.
- Keep sections clearly apart, each under its band heading (`.j-band-row`), never by a line or a box.
- Colour every figure by what it means: gold for money, turquoise for anything measured (its unit too), ink for plain percentages.
- Use tabular figures. Put a unit straight after its figure, smaller (12.5px), in the same colour. A space goes before %, as in "+25 %".
- Write crumbs, bands, the brand and total labels in widely spaced capitals. Only the level title is in sentence case.
- Make every tap target at least 44px tall: rows 68px, steps 52px, picks 52px.
- Keep 14px gutters on both sides and 76px clear under the bar.
- Use the action colour as text for back, add and a selected choice (`.j-btn.is-on`; a chosen tab is ink over the gold line, `.j-tabs`) (on Hemz, gold, which its approved screen shares with money; another product, the colour its constitution gives actions). Back names the level it goes back to.
- Make a tapped part the whole view, with at most two levels showing behind it, blurred. With reduced motion, the screen just changes, with no movement.
- Put the › only on rows that open.
- Give each level its title, a line saying what it adds up to, and its parts, as the map gives them. A part with contents of its own opens by the drill-in (`library/hypersolid.md`, Screen law 9), so detail is never crammed underneath. When a level holds more than its screen, the spacing is never shrunk: it goes back to the map, which alone decides what earns a level (`library/hypersolid.md`, step 2 and Spatial layer 1).
- Use only the kit's spacing values (gutters, row heights, gaps, the 76px under the bar). Spacing is never tightened to fit more in.

**Never**
- Never put content in boxes, cards, panels, borders or row dividers. The only filled thing is the (i) sheet; controls carry none (his picks of 12 November 2026, above).
- Never use a flat gold button or a gold background behind words. Gold is for text and edges; nothing carries a gold fill, a selected choice included (his word of 12 November 2026, above; the screens it was lifted from showed one, and his later word supersedes them there).
- Never use a colour without its meaning. Turquoise is never money, and gold is never a measurement.
- Never put the serif on anything except the hero money.
- Never put explanations on the screen. They go behind the (i).
- Never add shadows, glows or gradients to content. The only ones are the bar fade, the deep-level veil and the sheet's shadow.
- Never round corners past 2px on controls.
- Never introduce a size, colour, gap or timing that is not in `library/juku-style.css`, save the product's own colours from its constitution and a new part he approved by picture, added here (*What the kit does not draw yet*).

**The style lock** holds the first of these by machine (his ruling, 5 November 2026, 11:07, on [#363](https://github.com/Adonis80/how-we-build/issues/363): *"Style lock. A machine check on every build flags boxes, cards or borders round content (a highlighted control excepted, one hairline above a total); the reviewer compares the rest against the agreed reference build."*). `product-reads/style-lock.py build <paths>`, run by a product's `verify` on every build over its screens' own stylesheets, markup and scripts (`library/carries-sessions.md`, *Its machinery*), fails a border, outline or shadow on anything but a control or a top hairline on a total, a fill on anything but the page's ground and the (i) sheet (a control's fill included, save a press's flash and a line it draws, since controls carry none: his picks of 12 November 2026, above), a utility class drawing the same, and an element dressed as a control it is not (a choice class or `.j-field` on something that is no control, or a choice class on a typed field, which is drawn as `.j-field`), naming the file and line. A script (`.js`, `.mjs`, `.cjs`, `.ts`) is read for the markup it writes: the tags in its strings, judged as markup, and the classes and styles it puts on an element it makes with `createElement`, judged as that tag; on an element it did not make only a fill is flagged, and a class name a script computes is the reviewer's (the machine exam of 13 November 2026 in Hemz OS: the lock read no script, so a screen drawn by one passed unread). The kit's own stylesheet, read from here, is not the product's to scan. Everything else on this page, and anything the lock cannot see, the product's reviewer compares against the agreed reference build: the product's saved design (`library/hypersolid.md`, steps 6 and 7), and for the kit itself the formula screen above. `check.sh` runs its cases and `style-lock.py kit`: the stylesheet loads nothing from outside (no `@import`, no `url()` but `data:`), since every product loads it live, every value table (b) names is in it (#365's advisories), and no rule of it sets text size or letter spacing on a bare element from under a class, where it would outrank the kit's own control classes (the machine exam of 13 November 2026 in Hemz OS: the page's rule for every `button` and `input` drew Add at 13.5px where table (b) says 11.5px, the typed line and tabs at 13.5px where it says 16px, and no control's .02em; that rule now sits inside `:where()`, which weighs nothing, and no value changed). Not yet shown by a run in a product: no product's `verify` carries it yet, and the first that does is its first.

## (d) How a new screen is made from this

1. **Load the kit.** Load `library/juku-style.css` read from this repository at a pinned rulebook commit by the product's build, never a copy kept or edited in the product (`library/carries-sessions.md`, *Its pages*: "read from this repository, never copied down"); the product's own stylesheet sets every one of the kit's colour tokens from its constitution, its own approved themes included, so no product shows Hemz's colours by default. No product build does this yet: the first to do it shows it working. Put `.j-page` on the body and `.j-screen` on the root, and leave `data-theme` unset for Dark, or set it to `light` for Light (above); midnight waits for his picture.
2. **Build the frame.** `.j-stage` holds one `.j-level` per level, with `.is-deep` on every level below the top one. `.j-bar` sits after the stage and contains back or brand, then `.j-bar-rule`, the (i) and Done. `.j-info` is optional and opens from the (i). A build the product runs puts `.is-fill` on the root `.j-screen`, so it fills a phone's window and stands centred at 390px on anything wider; a board or picture leaves it off and draws at 390 × 844. A wider window's own use of its space is the desktop composition (*What the kit does not draw yet*), never this.
3. **Map the content from the product's map.** Each level gets `.j-head` (crumb, title, lead) and then a `.j-eqn.j-foot` of `.j-row`s in the map's order. Each row's operator comes from the maths, and each figure is coloured by its meaning. Every subtotal and total is a `.j-sum`.
4. **Use only `.j-` classes.** Write no inline styles (save step 5's `--i`, `--j-tab-x` and `--j-tab-w`) and no new values. If something has no class here, it is a design question: it goes to the designer by HyperSolid's steps 3 to 6, and don't invent a fix (*What the kit does not draw yet*).
5. **Wire the drill-in.** Tapping a row sets the levels to `.is-on`, `.is-behind-1` or `.is-behind-2` (`.is-off` for anything else) and puts `.is-forward` on the screen. Back drops the class from the screen and sets the leaving level to `.is-off`. Mark each arriving row `.j-in` with `--i`. Make the levels behind `inert`. On a row of choices, set `--j-tab-x` and `--j-tab-w` on `.j-tabs` to the chosen tab's left offset and width, so the gold line slides under it. A small set of options, each with a figure and its effect, sits under its band as a rail: `<div class="j-rail" role="radiogroup" aria-labelledby="<the band's id>">` holding one `<label class="j-option"><input type="radio" name="<a name no other rail on the screen shares>" value="…">` with `.j-option-name`, `.j-option-fig` and `.j-option-line` per option, one `checked`; it sits in a level, whose gutters it bleeds through. On `change`, scroll the chosen option into view (`scrollIntoView({inline:"nearest",block:"nearest"})`). Several rails stack down the level, one per band.

## (e) Self-check: answer yes to all eleven

1. Is every piece of content sitting on the ground, with no boxes, cards, borders or row dividers?
2. Is there exactly one hairline per total, directly above it, and no other line in the content but a control's own (a choice's border, a typed line, the tabs' line, an option's edge)?
3. Does each money figure appear in the money colour and each measured figure and its unit in the measure colour (on Hemz, gold and turquoise), with neither used for anything else, save the action colour where his picture shares it with money (Hemz's gold)?
4. Is the serif used only for the hero money?
5. On a level that adds up, do the operators sit in one 22px column, with the names lined up even where there is no operator?
6. Do the working rows sit at the bottom of the screen, within thumb reach, with every target at least 44px?
7. Are the crumbs, bands and total labels in spaced capitals, and only the title in sentence case?
8. Are back, add and a selected choice shown as text in the action colour (on Hemz, gold), and a chosen tab as ink over the gold line, with no flat button in it anywhere?
9. Does tapping a part make it the whole view, with the parent blurred behind and Back naming the parent, and does it simply switch with no movement when reduced motion is on?
10. Is every size, colour, gap and timing on the screen one of the values in `library/juku-style.css` (colours, the product's own), with no inline styles save each arriving row's `--i` stagger index and a row of choices' `--j-tab-x` and `--j-tab-w` (step (d)5)?
11. Is the spacing never squeezed to fit more, with a part that has contents of its own opening by the drill-in, and any level that holds more than its screen taken back to the map?
