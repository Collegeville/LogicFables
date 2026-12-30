# LogicFables

Say exactly what you mean. A daily discrete-math puzzle built around the mistakes careful people still make: negating "all" as "none", reading an if-then backwards, counting ordered picks for a group, forgetting an overlap. Each puzzle has four choices; one is right, and each of the other three is exactly what a named mistake produces. It is on the Math Fables shelf, and is built on [FablesCore](https://github.com/Collegeville/FablesCore).

> **Spoiler notice:** the puzzles and their answers are open content, and you're welcome to browse them. Reading ahead will spoil your own fun, so play first: [play LogicFables](https://collegeville.github.io/LogicFables/).

## Concepts

| Concept | Common mistakes |
| --- | --- |
| Logic (`logic`) | Negating "all" as "none" and "some" as "some not"; De Morgan's laws; the converse for the contrapositive; thinking a false "if" breaks an if-then; affirming the consequent; swapping "every" and "some" |
| Counting (`counting`) | Adding instead of multiplying; ordered picks for a group; forgetting the empty choice; overcounting "at least one"; treating identical things as different |
| Sums (`sums`) | n² for 1 + … + n; counting gaps instead of terms; forgetting the − 1 or the ÷ (r − 1) in a geometric sum |
| Pigeonhole (`pigeonhole`) | Stopping one short; planning for the best draw instead of the worst |
| Sets (`sets`) | Double counting the overlap; forgetting to add back the triple overlap; A ∖ B for B ∖ A |
| Induction (`induction`) | The wrong new term in the step; a step with no base case |
| Graphs (`graphs`) | Forgetting that every edge has two ends; odd degree sums; trees with n edges; where a walk over every road can start |
| Mixed (Sunday capstones) | Several of these at once |

Every puzzle ends with a one-line moral. Players get two tries.

## Preview

In GitHub Desktop, choose **Repository > Show in Finder** and double-click `index.html`. Add `?date=2026-12-10` to the end of the address to play another day; the bank covers 2026-12-10 through 2027-03-07. To read every puzzle with its answer and explanation, double-click `review.html` instead.

## How the puzzles are made and checked

Nothing is typed as an answer: everything is computed, and computed twice.

- **Templates.** Puzzles come from the templates in `tools/templates.py`: 33 across the seven concepts at levels 1 to 3, and 5 Sunday capstones. Each draws a few values from a seeded random stream (the setting, the numbers, the network), works out the right answer the usual way, and works out each wrong choice by applying its named mistake. The seven first-week drafts are among them, with varied values.
- **The checker.** `tools/check.py` works out every right answer again, independently. Statements are compared by their truth tables, or, for "all", "some" and "every … some", in every small world (every way three things can have a property, every relation between two small sets). Counts are made by listing every case, sums by adding the terms, induction steps by subtracting consecutive sums, and networks by trying every network or every walk. It rejects a draw, and draws new values, if the template's answer disagrees, if a wrong choice is secretly right, or if two choices read or mean the same. The build prints how many draws each check rejected.
- **The builder.** `node tools/build-bank.js` (or ask Claude to) plans the weeks, sends every slot to the checker in one batch over stdin, and writes `puzzles/bank.js`. Python 3 is needed, with the standard library only.
- **Weeks.** Each week takes two templates from each of levels 1, 2 and 3, spread over the concepts, and climbs from Monday to Saturday by difficulty; Sunday is a capstone that mixes several ideas. In the daily track a template returns only after four weeks, with new values, and no two puzzles anywhere in the bank are alike.
- **Difficulty** is scored from the template's level, its reasoning steps and the size of its objects.
- **The bank** has thirteen weeks of daily puzzles, less the three days before launch (88, from Thursday 2026-12-10 through 2027-03-07) and 104 Unlimited puzzles: three from each template and one from each capstone, across every concept and three levels. `test/fixtures/bank-v1.json` pins the first edition: later editions append weeks and Unlimited puzzles and never change a published puzzle, its ID or its number. The three puzzles laid out for the days before launch are held for 2027-03-22, 23 and 24, which makes 91 daily puzzles in the file. **Every day is filled only through 2027-03-07**; after that, FablesCore replays the collection on days without a new puzzle, until more weeks are added.

To add puzzles: add templates, append a new block of weeks and Unlimited slots after the last ones (as CodeFables' editions do), rebuild, and pin the old bank in a new fixture.

## Publishing

`.github/workflows/publish.yml` runs just after midnight US Central every day, on every push to `main`, and on demand. It runs the tests, builds `dist/` with `tools/build-site.js`, and deploys to GitHub Pages. Only daily puzzles through today are published, so tomorrow's answers cannot be read from the site.

## One-time settings

On the GitHub website, in this repo:

1. **Settings > Pages > Source:** choose **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** tick **Allow GitHub Actions to create and approve pull requests**, so the FablesCore update workflow can open pull requests.

## FablesCore

The `fables-core` folder is a copy of FablesCore (see `fables-core/VERSION`). The **Update FablesCore** workflow checks weekly for a newer release and opens a pull request with it.

## Decisions

- Logic needs no algebra system: statements are checked by truth tables and small worlds, and everything else by listing cases, so the checker uses Python's standard library only (no sympy).
- Two first-week drafts were changed, because the checker found two wrong choices that meant the same: "All the tests failed" and "No test passed" (now "Exactly one test failed"), and the converse and the inverse of an if-then, which are equivalent (the inverse is now "If not P, then Q").
- Two tries per puzzle.
- The color is plum (#6b2154), darker and browner than UDXFables' pink and InsightFables' fuchsia. The icon is ⇒; a truth table would have looked like DataFables' table icon.

## Tests

`npm test` (Node 20 or later and python3). It rebuilds the bank, so every answer is checked again, and checks it matches the committed file; checks the bank against the core's rules; checks that every explanation names the mistake behind each wrong choice, that templates don't repeat within four weeks, and that the first edition is unchanged; plants errors to show the checker catches them; and checks the published-site build.

## License

Code is under the [MIT License](LICENSE). Documents, written content, images, audio, and video are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-CONTENT](LICENSE-CONTENT). © 2026 Michael A. Heroux.

## Image policy

No photos or likenesses of any real person, living or dead, appear in this repo or on anything built from it. All images are created together with Claude, so Michael A. Heroux owns them and they are licensed CC BY 4.0. The only exception is Michael himself: his standard professional portrait and an occasional informal photo. Any other exception needs Michael's explicit approval for that specific case. Future contributors, including AI coding sessions, must follow this policy.
