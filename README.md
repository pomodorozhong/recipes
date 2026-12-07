# Recipes

My cooking log. Each dish has one file under [`recipes/`](recipes/) with a tested recipe, untested ideas, and a log of every time I make it: the ingredients I used, the cookware or kitchen appliance, how it turned out, and what to try next time.

## Tested and untested

Each recipe keeps what I've actually done apart from what I haven't tried yet:

- **Tested recipe:** only ingredients, steps and cookware that were used in a real attempt.
- **Untested:** the plan for the next attempt, other cooking methods, and tips. Nothing here has been tried.

After each attempt, move anything that was tried and helped into the tested recipe. Note in the attempt anything that didn't help.

## Layout

```text
recipes/
  <dish>.md      tested recipe, untested ideas, attempt log (newest first)
TEMPLATE.md      copy this to start a new dish
```

## Adding a dish

1. Copy [`TEMPLATE.md`](TEMPLATE.md) to `recipes/<dish>.md` (lowercase, words joined with `-`).
2. Write the starting recipe under "Plan for the next attempt". The tested recipe stays "Not made yet".
3. Each time you cook it, add an attempt at the top of the log.
4. Update the tested recipe to match what you actually did, and move tried ideas out of "Untested".

## Dishes

- [Protein pudding](recipes/protein-pudding.md)
