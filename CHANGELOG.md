# Changelog

## v1 — 2026-12-13

First release for the Merry Shipmas hackathon (Fetch.ai challenge "Get your agent hired").

- `uagents` agent using the Agent Chat Protocol, with a mailbox and a published manifest so it can be found on ASI:One.
- Replies in Spanish or English, based on the user's first message.
- Asks for the profile one question at a time: sex, age, weight (kg) and height (cm). Then asks for the goal: build muscle, balanced diet or lose weight.
- Daily calories with Mifflin-St Jeor, assuming light activity (×1.375), adjusted by goal (+300 / 0 / −500 kcal, never below 1200/1500 kcal).
- Free-text meal analysis with USDA FoodData Central: calories, protein, carbs and fat per item and in total. Lookups run in parallel with timeouts.
- Built-in catalog of about 60 common foods in Spanish and English with default portions. Understands grams, ml, cups, spoons and fractions.
- 2 or 3 concrete tips based on the goal and the meal.
- Commands: `perfil`/`profile` (start the profile again), `objetivo`/`goal` (change goal), `ayuda`/`help`.
- Per-user state in `ctx.storage`.
- 76 pytest tests that run without internet access.
