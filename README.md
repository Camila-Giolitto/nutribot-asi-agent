# NutriBot 🥗

A bilingual (Spanish/English) nutrition agent for **ASI:One**, built with Fetch.ai `uagents` for the **Merry Shipmas** hackathon (Fetch.ai challenge "Get your agent hired").

Describe a meal in plain words, such as *"2 huevos, tostada, café con leche"* or *"200 g chicken and rice"*. NutriBot looks up each food in **USDA FoodData Central**, returns the calories, protein, carbs and fat per item and in total, and gives 2 or 3 concrete tips for your goal.

> ⚠️ NutriBot is for information only. It is not medical advice and does not replace a doctor or dietitian.

## What it does

1. **Detects the language** (ES/EN) from your first message and keeps it for the whole conversation.
2. **Builds your profile**: sex, age, weight and height. You can send everything in one message (*"mujer, 30 años, 60 kg, 1,65"*) or one answer at a time; NutriBot confirms what it understood and asks only for what's missing.
3. **Asks for your goal**: build muscle, balanced diet or lose weight.
4. **Calculates your daily calories** with the Mifflin-St Jeor equation:
   - BMR = 10·weight + 6.25·height − 5·age + 5 (men) or − 161 (women)
   - Daily expenditure = BMR × 1.375. NutriBot doesn't ask about activity, so it assumes light activity.
   - Target = expenditure +300 kcal (build muscle), +0 (balanced) or −500 (lose weight), never below 1500 kcal for men or 1200 kcal for women.
5. **Analyzes meals**. It understands quantities (`2`, `una`, `half`, `1/2`), units (`g`, `kg`, `ml`, `taza`/`cup`, `cucharada`/`tbsp`, `slice`) and lists separated by `,` `y` `and` `+`. Portions it has to guess are labeled as estimated.
6. **Gives 2 or 3 tips** based on the goal and the meal: protein per meal, share of the daily target, % of calories from fat or carbs, and so on.

Commands: `perfil` / `profile` start the profile again · `objetivo` / `goal` change the goal · `ayuda` / `help`.

### Example

```
You:      2 huevos, tostada, café con leche
NutriBot: 🍽️ Tu comida
          • Huevos (100 g, porción estimada): … kcal · P … g · C … g · G … g
          • Tostada (30 g, porción estimada): … kcal · P … g · C … g · G … g
          • Cafe con leche (240 g, porción estimada): … kcal · …
          Total: … kcal · Proteína … g · Carbohidratos … g · Grasas … g
          Es el …% de tu meta diaria de … kcal.
          💡 Recomendaciones
          1. ...
```

## How it works

```
agent.py                 uagents wiring: chat protocol, ack, storage, timeouts
nutribot/
  i18n.py                language detection and every user-facing text (ES/EN)
  profile.py             profile parsing, Mifflin-St Jeor, goal targets
  meal_parser.py         free text → [MealItem(name, quantity, grams)]
  foods.py               ES/EN → USDA query catalog, default portions, units
  usda.py                FoodData Central client (per-100 g nutrients, timeouts, cache)
  nutrition.py           parallel lookups with a total deadline, scaling, totals
  recommendations.py     2 or 3 goal-based tips
  conversation.py        pure state machine: handle(state, text, lookup) → (state, reply)
  telemetry.py           Merry Shipmas user count (sender hashed with HMAC-SHA256, no message text)
tests/                   pytest; runs without network (sockets are blocked)
```

- The agent sends the `ChatAcknowledgement` **first**, then reports the message to Merry Shipmas in the background, then processes it.
- The conversation logic runs in a worker thread (`asyncio.to_thread`) under a 15 s limit. USDA lookups run in parallel, with a timeout of 3 s to connect and 5 s to read each one, and a 10 s limit for the whole meal. That way the reply always arrives in under 20 s.
- Each user's state is stored in `ctx.storage`, keyed by the sender's address.
- Privacy: the logs never contain message text or keys, only the language, the conversation step, the message length and a shortened sender address. The USDA key goes in the `X-Api-Key` header, never in the URL.

## Running it

Requires Python 3.10 or later (developed on 3.12).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env               # then fill in the values
python agent.py
```

On startup, `uagents` prints the agent's address and an **Agentverse Inspector** link. Open the link and connect the agent through the mailbox. After that, you can find it and chat with it on ASI:One.

### Tests

```bash
python -m pytest
```

The tests don't need internet access or API keys. USDA is replaced with fake responses.

## Environment variables (`.env`)

| Variable | Required | Description |
|---|---|---|
| `AGENT_SEED` | yes | Secret seed that determines the agent's address. Keep it fixed and private. |
| `USDA_API_KEY` | recommended | [Free FoodData Central key](https://fdc.nal.usda.gov/api-key-signup). If empty, `DEMO_KEY` is used, which has a very low hourly limit. |
| `MS_PROJECT_ID` | for the hackathon | Merry Shipmas project id. |
| `MS_INGEST_KEY` | for the hackathon | Merry Shipmas ingest key, sent in the `X-MS-Ingest-Key` header. It is also the HMAC key used to hash each sender. |
| `AGENT_PORT` | no | Local port (default `8000`). |

## Limitations

- Default portions are estimates. For better numbers, give grams (`150 g de arroz`).
- Foods missing from the built-in catalog are searched on USDA as typed, which works best in English.
- The activity level is fixed at "light" (×1.375).

## DECLARATION

Tools, services and AI used to build this project:

- **Claude Code** (Anthropic, model Claude Opus 5.5): AI coding assistant. It helped design the architecture and write the code, the tests and this documentation, under the author's direction and review.
- **uagents / uagents-core** (Fetch.ai): agent framework, Agent Chat Protocol, mailbox and Agentverse/ASI:One integration.
- **USDA FoodData Central API**: source of all nutrient data.
- **requests**, **python-dotenv**, **pytest**: open-source Python libraries.
- The Mifflin-St Jeor equation (Mifflin et al., 1990) for estimating basal metabolic rate.
