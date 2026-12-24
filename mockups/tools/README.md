# Mockup tools

Two small tools for building and checking clickable HTML mockups.

## Start a mockup
Copy `mockups/_starter.html` to `mockups/p6-<screen>.html` and change the screen.
It has the fonts, the app's colour tokens (same names and values as
`web/src/app/globals.css`), a 390x844 phone, a desktop frame, tab bar, card rows,
buttons, a sheet and a dialog with their motion, and switches for theme, state
and slow motion. Keep token values as they are.

## Check a mockup
Needs `web/node_modules` (run `npm install` in `web/`) and Microsoft Edge.

    node mockups/tools/check-mockup.mjs mockups/p6-<screen>.html --out <folder>

Flags: `--themes light,dark`, `--widths 1400,390,360`, `--states normal,error`,
`--click <selector>` (open something first), `--motion <selector> --at 0,100,300`
(save frames part way through an animation), `--frames ".phone, .desk"`,
`--config <file.json>`. The file takes the same names; a state can also be
`{"name": "many", "query": "count=15", "click": ["..."]}`.

It reports PASS, FAIL or SKIP for: tap targets under 44x44, text contrast under
4.5:1, sideways scroll at 390 and 360, console errors, Escape closing open sheets,
reduced motion, and colour tokens that differ from the app. It exits 1 on any
failure. Keep screenshots outside the repository.

## What a mockup must do to be checked
- Draw screens inside `.phone` or `.desk`; the toolbar is not judged.
- Read `theme` and `state` from the page address.
- Mark sheets with `role="dialog"`, and hidden layers with `inert` or `hidden`.
- Mark a deliberate sideways scroller with `data-xscroll`.

Not covered: focus visibility, motion driven by script frames, and how it looks.
Look at the screenshots.
