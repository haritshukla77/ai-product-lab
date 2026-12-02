---
name: quote-card
description: Create an SVG quote card for a customer review, testimonial, endorsement, or pull quote. Use this recipe when an attributed quotation is the main content of the graphic.
---

# Quote card

Default to `social-card`. Use the requested format when one is specified. Read
the brand guidelines and call `get_brand` for the canvas before drawing.

## Copy

- Preserve the quote verbatim, including capitalization and punctuation. Wrap it
  with SVG `tspan` elements at word boundaries without changing the words.
- Always credit the speaker with their supplied name and any supplied role or
  descriptor. Ask for attribution if it is missing.
- Treat the oversized quotation mark as decoration and keep it separate from
  the exact quote text.

## Layout

1. Fill the canvas with **primary**. Align the mark, quote, and attribution
   72 px from the left edge. Keep the same clearance on the right.
2. Place one opening quotation mark in **accent**, using the heading font,
   104 px at weight 700. Leave a visible gap below it.
3. Set the quote in **surface**, using the heading font, 64 px at weight 700
   and a line step of 1.15 times the font size. Use the available width
   between margins.
4. Start the attribution 32 px below the last quote line. Use the body font,
   30 px at weight 600 in **surface**. Wrap a long descriptor to its own line.
5. Center the block vertically and keep at least 72 px clear on the top and
   bottom. For longer quotes, reduce the quote size toward 40 px and rewrap
   as needed. If it still cannot fit, ask to use a roomier format or an
   approved excerpt.

Use explicit SVG dimensions, a matching viewBox, and the exact hex values and
font names from the tool. Check the quote, attribution, and line fit before saving.
