# Recipes

My cooking log. Each dish has its own folder under [`recipes/`](recipes/) with two kinds of file:

- **`recipe.toml`:** the recipe as pure data: ingredients, prep, cookware with its steps, tips, the plan for the next attempt, and the best score. This is the main source of truth. The planned search tool ([#1](https://github.com/pomodorozhong/recipes/issues/1)) will read it, and a planned build step will turn it into readable pages. Keys are English for agents; values are zh-Hant. The format will be refined as more recipes are added.
- **`attempts/<date>.md`:** one loose note per time I make it: what I did, how it turned out, and what to try next time. Any format works.

## Tested and untested

Every ingredient, step, cookware and tip in `recipe.toml` has `tested = true` only if it was done in a real attempt. Everything else is `tested = false`, and `next_attempt` lists what to try next.

After each attempt, set `tested = true` on anything that was tried and helped, and update `best` if the score went up. Note in the attempt anything that didn't help, and remove it or reword it in the recipe.

## Scores

Every attempt gets a score out of 4. Half points are fine.

- **4/4:** perfect. Don't change anything.
- **3/4:** I'd happily eat it, but there's still room to improve.
- **2/4:** edible, but something is clearly wrong.
- **1/4:** never again.

`best` in `recipe.toml` holds the highest score so far and the attempt it came from.

## Layout

```text
recipes/
  <dish>/
    recipe.toml          the recipe as data
    attempts/
      YYYY-MM-DD.md      one loose note per attempt
templates/
  recipe.toml            copy to start a new dish
  attempt.md             copy to log an attempt
```

## Adding a dish

1. Copy [`templates/recipe.toml`](templates/recipe.toml) to `recipes/<dish>/recipe.toml` (lowercase, words joined with `-`).
2. Fill it in with everything marked `tested = false`, and put the starting plan in `next_attempt`.

## Logging an attempt

1. Add `recipes/<dish>/attempts/YYYY-MM-DD.md`, starting from [`templates/attempt.md`](templates/attempt.md) or just writing freely.
2. Update `recipe.toml`: set `tested = true` on what you did, update `best`, and refresh `next_attempt`.

## Dishes

- [高蛋白布丁 (protein pudding)](recipes/protein-pudding/recipe.toml)
- [咖啡高蛋白布丁 (coffee protein pudding)](recipes/coffee-pudding/recipe.toml)
