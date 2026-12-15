# Changelog

## v1.1 — 2026-12-15

**Why:** in a simulated first visit, the user typed the whole profile in one message ("soy mujer, 30 años, 60 kg y 1,65"). NutriBot only kept the sex and asked for the age again, which led to an error. It took 7 messages to get the first meal analysis.

- The whole profile, and optionally the goal, can now come in one message: *"female, 30, 60 kg, 165 cm, lose weight"*. Numbers with a unit (kg, lbs, cm, m, years) go to their field. Numbers without a unit fill the missing fields in order (age, weight, height), and values below 3 are read as a height in metres.
- If something is missing, NutriBot asks only for that. Answering one question at a time still works.
- NutriBot confirms what it understood ("Anotado: mujer · 30 años · 60 kg · 165 cm"), so mistakes are easy to spot and fix with *perfil*/*profile*.
- The first question now invites the user to send everything at once.
- Food names keep their accents in replies ("Café con leche").
- Messages to the first meal analysis: 7 → 3. Tests: 76 → 91.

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
