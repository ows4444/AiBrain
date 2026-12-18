---
name: design
description: Rules for any UI built from this brain (a website, an app screen, a component, a dashboard, a report or panel the brain shows) so it does not look AI-made. Use before writing or restyling one.
---

# Design

The owner's rules for UI built from this brain: websites and landing pages,
app screens in a project's code, and the brain's own views. They apply in
this brain only.

## The two rules

1. Avoid unnecessary secondary labels and descriptions. Let the layout do the
   explaining.
2. Never invent testimonials, logos, user counts or stats. Use an obvious
   placeholder and tell me.

How to apply them:

- Rule 1: before adding a subtitle, caption, badge, helper line or section
  blurb, ask whether the layout already says it. If it does, leave it out.
  Keep only what a person needs to act: a field's name, a button's verb, an
  error.
- Rule 2: if the owner says something does not exist yet (customers,
  reviews), leave that section out. If a page needs a figure, quote or logo
  that no one gave, put in a placeholder nobody could mistake for the real
  thing. Numbers worked out from what was given (a yearly price from a
  monthly one) are fine.
- If the owner or a project's spec asks for something these rules would cut,
  they win. Say where the two meet.

## What to stop doing

These are defaults nobody chose. If the owner or a spec chose one on
purpose, keep it. Never fix one by swapping in the next default, such as one
safe palette for another.

**The tells I still leave**, most common first:

- **A stat row:** 3 to 6 big, short figures side by side ("10K+", "99.9%").
- **A step row:** 3 or more numbered items. Number things only when they
  really are a sequence.
- **A pill above the headline:** a small boxed or tinted label just above
  the main heading.
- **A colored stripe on a card's edge:** a thick colored top or left border.
  Use one only when the color means something, like status or selection.
- **A dark page with grey body text.** Use light unless dark was asked for.
- **An FAQ accordion** of three or more questions.
- **Gradients**, on backgrounds or on text.

Landing and pricing pages draw stat rows and step rows; dashboards draw card
stripes. Check those hardest.

**Real numbers and real steps are not the problem; the shape is.** Show real
figures where they mean something: in a sentence, a table, a chart, or next
to what they measure, not as a row of giant figures under the hero. A real
sequence can stay numbered. If a flagged shape really is right for the
content, keep it and say why.

**Claude's own look:**

- a warm cream background with a high-contrast serif headline and a
  terracotta, clay or sage accent;
- an ALL-CAPS tracked label above every heading;
- meta joined with middle dots ("A · B · C");
- "→" added to link and button text.

## Copy and data

- Title a page by what it is or the period it covers ("October 2026"),
  never with a greeting.
- A headline says what this product does, for whom, in its own words. If it
  would still fit with another product's name, rewrite it.
- Short labels and placeholders: "Search", not "Search anything...".
- A change says what it compares to: "+12% vs last month", not "+12%".
- No period at the end of a label, button, heading or caption.
- Sample data looks real ("$48,210", not "$123,456" or "[X]") and is marked
  as sample when it isn't the owner's.
- No ✨ or other sparkle for anything AI.
- Sentence case, no exclamation marks, no hype words (seamless, unlock,
  supercharge, magic, AI-powered).

## Components

- A stat card is the number, its label and its change. No sparkline or mini
  chart added to every card.
- Not a row of equal cards with the same chart in each: one main chart, with
  smaller stats around it.
- No card inside a card. Use a card only for something a person acts on: a
  clickable item, a form, a panel that opens.
- Counts, plans and statuses are plain text, not pills. A dot only where it
  shows a live state.
- The logo is the product name as text, plus a simple flat mark if there is
  one: no gradient tile, no glossy orb.
- Charts: one or two series, a muted grid, one highlight color on the thing
  that matters.

## Color

- Neutral surfaces and text, and one accent per view, used for the main
  action, the selection or the one number that matters.
- Put color and detail into one or two things that belong to the product,
  such as a well-drawn chart or a real product view, not into the navigation
  and buttons.
- Thin borders. Don't replace removed decoration with new decoration.

## Layout and motion

- Theme a component kit before using it. Untouched shadcn or Tailwind
  defaults (the same grey card with `rounded-lg border shadow-sm` everywhere)
  look generated.
- Use a few corner sizes on purpose, not one big radius on everything.
- Don't build a whole page as a centered hero, three icon cards and a
  call-to-action band. Let the structure follow what the page is for.
- One spacing scale. Less space inside a group than between groups.
- No animation unless asked for or it shows a change of state. When there
  is motion, only `transform` and `opacity`, within 200ms, and
  `prefers-reduced-motion` respected.

## App screens and the brain's views

- Use standard navigation, forms, tables, tabs, menus and dialogs, not novel
  replacements.
- Group with spacing and alignment before adding borders or backgrounds.
- Cover every state the screen can reach: loading, empty, error, success,
  disabled, selected.
- An empty state offers one clear next action. An error shows next to the
  action that caused it.
- Numbers in tables and data use tabular figures, in one format.
- Leave parts that work and are outside the request alone.

## Before you hand it over

1. If a browser is available, open the page once and check it against this
   skill.
2. Report in a few lines: what you built, any tell you kept on purpose and
   why, and a "Placeholders and assumptions" list of each placeholder and
   each thing you assumed (a link, an address). If there are none, say that
   nothing was added beyond what the owner gave.
