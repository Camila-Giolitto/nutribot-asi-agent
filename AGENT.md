![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-2E5C63)

# NutriBot: meal calories and macros, with goal-based tips (ES/EN)

Describe what you ate in plain words. NutriBot looks up each food in **USDA FoodData Central** and returns the **calories, protein, carbs and fat** per item and in total. It also calculates your **daily calorie target** (Mifflin-St Jeor) and gives **2 or 3 concrete tips** for your goal: build muscle, balanced diet or lose weight. It replies in **Spanish or English**, based on your first message, in under 20 seconds.

## Try it

Send your profile and goal in one message:

```
Female, 30, 60 kg, 165 cm, I want to lose weight
```

Then send a meal:

```
2 eggs, toast and coffee with milk
```

In Spanish:

```
Mujer, 30 años, 60 kg, 1,65, quiero bajar de peso
```
```
200 g de pollo, arroz y ensalada
```

## Input

1. **Profile:** sex, age, weight (kg or lbs) and height (cm or m), plus an optional goal. You can send it all in one message or answer one question at a time.
2. **Meals:** free text. Quantities (`2`, `half`, `1/2`, `una`) and units (`g`, `kg`, `ml`, `cup`/`taza`, `tbsp`/`cucharada`, `slice`) are understood. Separate foods with `,`, `and`/`y` or `+`.

Commands: `profile`/`perfil` starts over · `goal`/`objetivo` changes the goal · `help`/`ayuda`.

## Output

```
🍽️ Your meal
• Eggs (100 g, estimated portion): … kcal · P … g · C … g · F … g
• Toast (30 g, estimated portion): …
Total: … kcal · Protein … g · Carbs … g · Fat … g
That's …% of your daily target of … kcal.
💡 Tips
1. …
2. …
```

## Use cases

- Log a meal and see its calories and macros instantly, without an app or an account.
- Check whether a meal fits a weight-loss or muscle-gain plan.
- Get practical tips: protein per meal, portion size, fat or carb balance.

## Limitations

- Portions are estimated unless you give grams. For better numbers, write `150 g rice`.
- The activity level is assumed to be light (×1.375).
- For information only. **Not medical advice**: it does not replace a doctor or dietitian.

## Credits

Data: USDA FoodData Central. Built with Fetch.ai uAgents for the Merry Shipmas hackathon. Source code: https://github.com/Camila-Giolitto/nutribot-asi-agent
