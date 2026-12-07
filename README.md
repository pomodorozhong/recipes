# Recipes

My cooking log. Each dish has its own folder under [`recipes/`](recipes/) with two kinds of file:

- **`recipe.md`:** the best version so far, kept tidy and in a fixed format. This is the main source of truth, and what the planned search tool ([#1](https://github.com/pomodorozhong/recipes/issues/1)) will read.
- **`attempts/<date>.md`:** one loose note per time I make it: what I did, how it turned out, and what to try next time. Any format works.

## Tested and untested

Each `recipe.md` keeps what I've actually done apart from what I haven't tried yet:

- **Tested recipe:** only ingredients, steps and cookware that were used in a real attempt.
- **Untested:** the plan for the next attempt, other cooking methods, and tips. Nothing here has been tried.

After each attempt, move anything that was tried and helped into the tested recipe. Note in the attempt anything that didn't help.

## Layout

```text
recipes/
  <dish>/
    recipe.md            tested recipe and untested ideas
    attempts/
      YYYY-MM-DD.md      one loose note per attempt
templates/
  recipe.md              copy to start a new dish
  attempt.md             copy to log an attempt
```

## Adding a dish

1. Copy [`templates/recipe.md`](templates/recipe.md) to `recipes/<dish>/recipe.md` (lowercase, words joined with `-`).
2. Write the starting recipe under "Plan for the next attempt". The tested recipe stays "Not made yet".

## Logging an attempt

1. Add `recipes/<dish>/attempts/YYYY-MM-DD.md`, starting from [`templates/attempt.md`](templates/attempt.md) or just writing freely.
2. Update `recipe.md`: the tested recipe, the best result, and move anything tried out of "Untested".

## Dishes

- [Protein pudding](recipes/protein-pudding/recipe.md)
