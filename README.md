# Recipes

My cooking log. Each dish has its own folder under [`recipes/`](recipes/) with two kinds of file:

- **`recipe.toml`:** the recipe as pure data, in zh-Hant and English: ingredients, the steps grouped into stages, tips, the plan for the next attempt, and the best score. This is the only source of truth: the site and the planned search ([#1](https://github.com/pomodorozhong/recipes/issues/1)) both read it. The format will be refined as more recipes are added.
- **`attempts/<date>.md`:** one loose note per time I make it: what I did, how it turned out, and what to try next time. Any format works.

[`vocab.toml`](vocab.toml) holds the shared names: every ingredient and piece of cookware has an English id, a zh-Hant name and an English name. Recipes refer to them by id, so the same thing is always called the same, in both languages.

## The recipe format

Keys are English. Text people read is written in both languages as `{ zh = "…", en = "…" }`, except `next_attempt`, which is a zh-Hant to-do list. [`templates/recipe.toml`](templates/recipe.toml) shows every field.

- **`ingredients`:** one entry per ingredient, with its vocab `id`, its `amount` in both languages, and `optional = true` if the dish works without it.
- **`stages`:** the steps in order, grouped the way they're cooked. `kind` is `mix`, `rest`, `cook` or `finish`; it sets the stage's default name and its colour on the site, and `name` overrides the name. A `cook` stage names its `cookware`. Cook stages with the same `method` (an id such as `stir-fry`) are done in order, as one way to cook the dish; different methods are alternatives, and the site shows one of them. If one cook stage has a `method`, they all need one. If none does, the cookware is the method, so two stages with the same cookware are done in order and stages with different cookware are alternatives. Any other stage that belongs to only one way to cook, such as draining what was boiled, takes that `method` too; without it, the stage always shows. `total_min` is the whole recipe's time with that method, so only one of its stages has it.
- **Steps** write `{id}` where an ingredient goes, such as `{egg}拌勻`; the site shows that ingredient's amount and name there. A step can have `timer_min`.
- **`tips`:** short notes in both languages.

## Tested and untested

Every ingredient, step and tip has `tested = true` only if it was done in a real attempt. Everything else is `tested = false`, and `next_attempt` lists what to try next. The site shows untested steps and tips dimmed, with an "untested" label, and shows the first tested cooking method.

After each attempt, set `tested = true` on anything that was tried and helped, and update `best` if the score went up. Note in the attempt anything that didn't help, and remove it or reword it in the recipe.

## Scores

Every attempt gets a score out of 4. Half points are fine.

- **4/4:** perfect. Don't change anything.
- **3/4:** I'd happily eat it, but there's still room to improve.
- **2/4:** edible, but something is clearly wrong.
- **1/4:** never again.

`best` in `recipe.toml` holds the highest score so far and the attempt it came from.

## The command line and the site

[`scripts/recipes.py`](scripts/recipes.py) reads every recipe. It needs only [uv](https://docs.astral.sh/uv/) and no other installs.

```sh
uv run scripts/recipes.py check    # validate vocab.toml and every recipe.toml
uv run scripts/recipes.py build    # check, then write the site to _site/
```

`check` fails, naming the file and the field, on an unknown or misplaced key, a missing zh-Hant or English text, an ingredient or cookware id that isn't in `vocab.toml`, a `{id}` that isn't one of the recipe's ingredients, a step whose zh-Hant and English texts mention different ingredients, or a `best` score or attempt that doesn't exist.

`build` writes a static site: an index and one page per dish, zh-Hant at the root and English under `en/`, with a button to switch between them, and light and dark modes that follow the device. Open `_site/index.html` to preview it. `_site/` isn't committed.

The [Site workflow](.github/workflows/site.yml) runs `build` on every pull request, so a broken recipe fails before it's merged, and deploys the site to GitHub Pages on every push to `main`: <https://pomodorozhong.github.io/recipes/>.

## Layout

```text
recipes/
  <dish>/
    recipe.toml          the recipe as data
    attempts/
      YYYY-MM-DD.md      one loose note per attempt
vocab.toml               shared ingredient and cookware names
scripts/recipes.py       check and build
site/style.css           the site's stylesheet
.github/workflows/
  site.yml               build on pull requests, deploy to GitHub Pages from main
templates/
  recipe.toml            copy to start a new dish
  attempt.md             copy to log an attempt
```

## Adding a dish

1. Add any new ingredients or cookware to `vocab.toml`.
2. Copy [`templates/recipe.toml`](templates/recipe.toml) to `recipes/<dish>/recipe.toml` (lowercase, words joined with `-`).
3. Fill it in with everything marked `tested = false`, and put the starting plan in `next_attempt`.
4. Run `uv run scripts/recipes.py check`.

## Logging an attempt

1. Add `recipes/<dish>/attempts/YYYY-MM-DD.md`, starting from [`templates/attempt.md`](templates/attempt.md) or just writing freely.
2. Update `recipe.toml` in both languages: set `tested = true` on what you did, update `best`, and refresh `next_attempt`.
3. Run `uv run scripts/recipes.py check`.

## Dishes

- [高蛋白布丁 (protein pudding)](recipes/protein-pudding/recipe.toml)
- [咖啡高蛋白布丁 (coffee protein pudding)](recipes/coffee-pudding/recipe.toml)
- [雞胸肉炒飯 (chicken fried rice)](recipes/chicken-fried-rice/recipe.toml)
