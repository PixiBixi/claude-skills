# Reviewing a live site

An opinion on a site that exists, with no redesign asked. No question rounds and no brief: the output is the report below.

## Gather

1. Round 0 of the skill: `sitemap-inventory.py` on the site, response headers and payload sizes of the home page, the stack read from the HTML.
2. Captures with `screenshot.sh`, twice per page: the first screen (default), then the whole page (`full`, with the site's static or reduced-motion switch when it has one). Do it for the home page and one sample of the most common template of the inventory (an article for a blog, a product for a shop).
3. A full-page capture is too tall to read as one image (a 375px one is scaled down to an unreadable strip): cut it into screen-high slices first, `magick <width>-<theme>.png -crop x1800 +repage <width>-<theme>-%02d.png`, and open the slices.
4. Open the captures at 375 and 1440px in both themes before writing anything. Apply the Screenshots section of `prototype-checklist.md`: a blank, unstyled or same-theme capture is a failed capture, reported as such.

## Judge

1. Name the surface mode of each page reviewed (see SKILL.md): it decides what the first screen owes the visitor.
2. Walk "Readability and look" and "Performance" of `prototype-checklist.md` against the captures and the HTML.
3. Split what was found in two: design and UX (hierarchy, first screen, navigation, copy, the AI-look items) and technique (weight, caching, fonts, images, headers, SEO tags, accessibility).

## Verify each finding before it ships

A review full of unchecked findings costs the reader more than no review.

| Finding comes from | It is stated only after |
|---|---|
| A capture | opening that capture at the width and theme named |
| The CSS or HTML | reading the rule and checking nothing else replaces it (a hidden menu: look for its mobile replacement) |
| A subagent or a static detector | rereading its evidence yourself; padding, contrast and font sizes read statically are wrong whenever the style sits on a nested element or is set at runtime |
| A single timing | labelling it a single measure, never a latency |

Anything about motion, hover, focus, keyboard or a real device goes under "not verified" unless it was seen in a real browser.

## The report

In the user's language, in this order:

1. One sentence: the stack, the weight of the home page, the overall verdict.
2. **To fix**, ranked by impact on the visitor, each with where it shows (width, theme, selector or URL), why it matters and the fix. Design and technique in one list. Only findings that passed the table above: a suspicion (a blank area in a capture, a number not recounted) goes under "Not verified", never here.
3. **Done well**, three to five items: a review that only lists defects gets the good parts refactored away.
4. **Inventory**: templates and counts copied from the script output, never re-added by hand, and what they reveal (thin tag pages, untranslated sections).
5. **Not verified**, with where one would look.
6. The path of the captures.

Taste (a font, an easing, a colour) is labelled as taste, not as a defect. The site belongs to someone: no mockup, no redesign proposal and no question round unless asked.
