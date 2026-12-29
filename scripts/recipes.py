#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check the recipes and build the recipe site.

    uv run scripts/recipes.py check
    uv run scripts/recipes.py build [--out _site]

`check` validates vocab.toml and every recipes/<dish>/recipe.toml.
`build` runs the same checks, then writes a static site (zh-Hant at the
root, English under en/) that GitHub Pages can serve as is.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECIPES_DIR = ROOT / "recipes"
VOCAB_FILE = ROOT / "vocab.toml"
SITE_ASSETS = ROOT / "site"
REPO_URL = "https://github.com/pomodorozhong/recipes"

LANGS = ("zh", "en")
HTML_LANG = {"zh": "zh-Hant", "en": "en"}
SCORES = {1, 1.5, 2, 2.5, 3, 3.5, 4}
STAGE_KINDS = {
    "mix": {"zh": "混合", "en": "Mix"},
    "rest": {"zh": "靜置", "en": "Rest"},
    "cook": {"zh": "加熱", "en": "Cook"},
    "finish": {"zh": "完成", "en": "Finish"},
}
REF = re.compile(r"\{([a-z0-9-]+)\}")
METHOD_ID = re.compile(r"[a-z0-9-]+")

UI = {
    "zh": {
        "site": "我的食譜",
        "switch": "English",
        "ingredients": "材料",
        "tips": "提示",
        "next": "下次試試",
        "untested": "未試過",
        "optional": "可省略",
        "best": "最佳 {score}/4",
        "not_made": "還沒做過",
        "minutes": "{n} 分鐘",
        "timer": "計時 {n} 分鐘",
        "other_ways": "其他做法（未試過）：",
        "other_ways_tested": "其他做法：",
        "all": "所有食譜",
        "count": "{n} 道菜",
    },
    "en": {
        "site": "My recipes",
        "switch": "中文",
        "ingredients": "Ingredients",
        "tips": "Tips",
        "next": "Next time",
        "untested": "Untested",
        "optional": "optional",
        "best": "Best {score}/4",
        "not_made": "Not made yet",
        "minutes": "{n} min",
        "timer": "{n} min timer",
        "other_ways": "Other ways (untested): ",
        "other_ways_tested": "Other ways: ",
        "all": "All recipes",
        "count": "{n} dishes",
    },
}


# ---------------------------------------------------------------- loading


@dataclass
class Problems:
    items: list[str] = field(default_factory=list)

    def add(self, where: str, message: str) -> None:
        self.items.append(f"{where}: {message}")


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def load_toml(path: Path, problems: Problems) -> dict | None:
    try:
        with path.open("rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        problems.add(rel(path), "file not found")
    except tomllib.TOMLDecodeError as error:
        problems.add(rel(path), f"not valid TOML: {error}")
    return None


def unknown_keys(table: dict, allowed: set[str], where: str, problems: Problems) -> None:
    for key in table:
        if key not in allowed:
            problems.add(where, f"unknown key `{key}` (a plain key after a [table] header lands inside that table)")


def missing_keys(table: dict, required: set[str], where: str, problems: Problems) -> None:
    for key in sorted(required - table.keys()):
        problems.add(where, f"missing `{key}`")


def check_text(value, where: str, problems: Problems) -> bool:
    """A user-facing text: { zh = "...", en = "..." }, both non-empty."""
    if not isinstance(value, dict):
        problems.add(where, 'must be { zh = "…", en = "…" }')
        return False
    ok = True
    for lang in LANGS:
        if not isinstance(value.get(lang), str) or not value[lang].strip():
            problems.add(where, f"missing the {lang} text")
            ok = False
    for key in value.keys() - set(LANGS):
        problems.add(where, f"unknown language `{key}`")
        ok = False
    return ok


def check_bool(table: dict, key: str, where: str, problems: Problems, required: bool) -> None:
    if key not in table:
        if required:
            problems.add(where, f"missing `{key}`")
        return
    if not isinstance(table[key], bool):
        problems.add(f"{where} {key}", "must be true or false")


def check_minutes(table: dict, key: str, where: str, problems: Problems) -> None:
    if key in table and (not isinstance(table[key], int) or isinstance(table[key], bool) or table[key] <= 0):
        problems.add(f"{where} {key}", "must be a whole number of minutes above 0")


def check_vocab(vocab: dict, problems: Problems) -> None:
    where = rel(VOCAB_FILE)
    unknown_keys(vocab, {"ingredients", "cookware"}, where, problems)
    for section in ("ingredients", "cookware"):
        entries = vocab.get(section)
        if not isinstance(entries, dict) or not entries:
            problems.add(where, f"missing the [{section}.<id>] entries")
            continue
        for entry_id, entry in entries.items():
            spot = f"{where} {section}.{entry_id}"
            if not isinstance(entry, dict):
                problems.add(spot, "must be a table")
                continue
            allowed = {"zh", "en", "pantry"} if section == "ingredients" else {"zh", "en"}
            unknown_keys(entry, allowed, spot, problems)
            for lang in LANGS:
                if not isinstance(entry.get(lang), str) or not entry[lang].strip():
                    problems.add(spot, f"missing the {lang} name")
            check_bool(entry, "pantry", spot, problems, required=False)


TOP_KEYS = {"id", "name", "category", "servings", "description", "next_attempt", "best", "ingredients", "stages", "tips"}
TOP_REQUIRED = {"id", "name", "category", "servings", "description", "ingredients", "stages"}


def check_recipe(path: Path, recipe: dict, vocab: dict, problems: Problems) -> None:
    where = rel(path)
    dish = path.parent.name
    unknown_keys(recipe, TOP_KEYS, where, problems)
    missing_keys(recipe, TOP_REQUIRED, where, problems)

    if "id" in recipe and recipe["id"] != dish:
        problems.add(f"{where} id", f"must match its folder name `{dish}`")
    for key in ("name", "category", "servings", "description"):
        if key in recipe:
            check_text(recipe[key], f"{where} {key}", problems)

    next_attempt = recipe.get("next_attempt", [])
    if not isinstance(next_attempt, list) or not all(isinstance(item, str) for item in next_attempt):
        problems.add(f"{where} next_attempt", "must be a list of strings")

    if "best" in recipe:
        best = recipe["best"]
        spot = f"{where} best"
        if not isinstance(best, dict):
            problems.add(spot, "must be a table")
        else:
            unknown_keys(best, {"score", "attempt"}, spot, problems)
            missing_keys(best, {"score", "attempt"}, spot, problems)
            score = best.get("score")
            if "score" in best and (not isinstance(score, (int, float)) or isinstance(score, bool) or score not in SCORES):
                problems.add(f"{spot}.score", "must be 1 to 4 in half points")
            attempt = best.get("attempt")
            if isinstance(attempt, str):
                if not (path.parent / "attempts" / f"{attempt}.md").is_file():
                    problems.add(f"{spot}.attempt", f"no attempt note attempts/{attempt}.md")
            elif "attempt" in best:
                problems.add(f"{spot}.attempt", 'must be a date string like "2026-12-20"')

    # check_vocab reports a section that isn't a table; treat it as empty here.
    known_ingredients, known_cookware = (
        section if isinstance(section, dict) else {} for section in (vocab.get("ingredients"), vocab.get("cookware"))
    )

    ingredient_ids: set[str] = set()
    ingredients = recipe.get("ingredients", [])
    if not isinstance(ingredients, list) or not ingredients:
        problems.add(f"{where} ingredients", "needs at least one [[ingredients]] entry")
        ingredients = []
    for index, item in enumerate(ingredients, 1):
        spot = f"{where} ingredient {index}"
        if not isinstance(item, dict):
            problems.add(spot, "must be a table")
            continue
        unknown_keys(item, {"id", "amount", "tested", "optional"}, spot, problems)
        missing_keys(item, {"id", "amount"}, spot, problems)
        item_id = item.get("id")
        if "id" in item and not isinstance(item_id, str):
            problems.add(f"{spot}.id", "must be a string")
        if isinstance(item_id, str):
            if item_id not in known_ingredients:
                problems.add(spot, f"`{item_id}` is not in vocab.toml [ingredients]")
            if item_id in ingredient_ids:
                problems.add(spot, f"`{item_id}` is listed twice")
            ingredient_ids.add(item_id)
        if "amount" in item:
            check_text(item["amount"], f"{spot}.amount", problems)
        check_bool(item, "tested", spot, problems, required=True)
        check_bool(item, "optional", spot, problems, required=False)

    stages = recipe.get("stages", [])
    if not isinstance(stages, list) or not stages:
        problems.add(f"{where} stages", "needs at least one [[stages]] entry")
        stages = []
    timed_methods: set[str] = set()
    cook_stages = [s for s in stages if isinstance(s, dict) and s.get("kind") == "cook"]
    named_methods = any("method" in s for s in cook_stages)
    method_ids = [s.get("method", s.get("cookware")) for s in cook_stages]
    for index, stage in enumerate(stages, 1):
        spot = f"{where} stage {index}"
        if not isinstance(stage, dict):
            problems.add(spot, "must be a table")
            continue
        unknown_keys(stage, {"kind", "name", "method", "cookware", "total_min", "steps"}, spot, problems)
        missing_keys(stage, {"kind", "steps"}, spot, problems)
        kind = stage.get("kind")
        if kind is not None and (not isinstance(kind, str) or kind not in STAGE_KINDS):
            problems.add(f"{spot}.kind", f"must be one of {', '.join(STAGE_KINDS)}")
        if "name" in stage:
            check_text(stage["name"], f"{spot}.name", problems)
        if "method" in stage and (not isinstance(stage["method"], str) or not METHOD_ID.fullmatch(stage["method"])):
            problems.add(f"{spot}.method", "must be lowercase words joined with `-`")
        elif "method" in stage and kind != "cook" and stage["method"] not in method_ids:
            problems.add(f"{spot}.method", f"no cook stage uses method `{stage['method']}`")
        if kind == "cook":
            if named_methods and "method" not in stage:
                problems.add(spot, "missing `method`: when one cook stage has it, all of them need it")
            cookware = stage.get("cookware")
            if cookware is None:
                problems.add(spot, "a cook stage needs `cookware`")
            elif not isinstance(cookware, str) or cookware not in known_cookware:
                problems.add(f"{spot}.cookware", f"`{cookware}` is not in vocab.toml [cookware]")
            check_minutes(stage, "total_min", spot, problems)
            method = stage.get("method", cookware)
            if "total_min" in stage and isinstance(method, str):
                if method in timed_methods:
                    problems.add(f"{spot}.total_min", f"method `{method}` already has a total_min")
                timed_methods.add(method)
        else:
            for key in ("cookware", "total_min"):
                if key in stage:
                    problems.add(f"{spot}.{key}", "only a cook stage takes this")

        steps = stage.get("steps", [])
        if not isinstance(steps, list) or not steps:
            problems.add(spot, "needs at least one [[stages.steps]] entry")
            steps = []
        for step_index, step in enumerate(steps, 1):
            step_spot = f"{spot} step {step_index}"
            if not isinstance(step, dict):
                problems.add(step_spot, "must be a table")
                continue
            unknown_keys(step, {"text", "tested", "timer_min"}, step_spot, problems)
            missing_keys(step, {"text"}, step_spot, problems)
            check_bool(step, "tested", step_spot, problems, required=True)
            check_minutes(step, "timer_min", step_spot, problems)
            if "text" in step and check_text(step["text"], f"{step_spot}.text", problems):
                for lang in LANGS:
                    if re.search(r"[{}]", REF.sub("", step["text"][lang])):
                        problems.add(f"{step_spot}.text", f"the {lang} text has a `{{…}}` that isn't a lowercase id")
                refs = {lang: set(REF.findall(step["text"][lang])) for lang in LANGS}
                for ref in sorted(refs["zh"] | refs["en"]):
                    if ref not in ingredient_ids:
                        problems.add(step_spot, f"{{{ref}}} is not one of this recipe's ingredients")
                if refs["zh"] != refs["en"]:
                    problems.add(step_spot, "the zh and en texts mention different ingredients")

    if not any(isinstance(s, dict) and s.get("kind") == "cook" for s in stages):
        problems.add(where, "needs at least one cook stage")

    tips = recipe.get("tips", [])
    if not isinstance(tips, list):
        problems.add(f"{where} tips", "must be a list of [[tips]] entries")
        tips = []
    for index, tip in enumerate(tips, 1):
        spot = f"{where} tip {index}"
        if not isinstance(tip, dict):
            problems.add(spot, "must be a table")
            continue
        unknown_keys(tip, {"text", "tested"}, spot, problems)
        missing_keys(tip, {"text"}, spot, problems)
        if "text" in tip:
            check_text(tip["text"], f"{spot}.text", problems)
        check_bool(tip, "tested", spot, problems, required=True)


def load_all() -> tuple[dict, list[dict], Problems]:
    problems = Problems()
    vocab = load_toml(VOCAB_FILE, problems) or {}
    if vocab:
        check_vocab(vocab, problems)
    recipes = []
    for path in sorted(RECIPES_DIR.glob("*/recipe.toml")):
        recipe = load_toml(path, problems)
        if recipe is None:
            continue
        check_recipe(path, recipe, vocab, problems)
        recipes.append(recipe)
    if not recipes and not problems.items:
        problems.add(rel(RECIPES_DIR), "no recipes/<dish>/recipe.toml files found")
    return vocab, recipes, problems


# ---------------------------------------------------------------- building

e = html.escape


def is_tested(stage: dict) -> bool:
    return any(step.get("tested") for step in stage["steps"])


def method_id(stage: dict) -> str | None:
    """The cooking method a stage belongs to; None for a stage every method shares."""
    return stage.get("method", stage.get("cookware"))


def cook_methods(recipe: dict) -> list[list[dict]]:
    """The ways to cook a dish, each a list of cook stages done in order.

    Stages with the same `method` belong together; without one, the cookware is the method.
    """
    methods: dict[str, list[dict]] = {}
    for stage in recipe["stages"]:
        if stage["kind"] == "cook":
            methods.setdefault(method_id(stage), []).append(stage)
    return list(methods.values())


def shown_method(recipe: dict) -> list[dict]:
    """The page shows one way to cook: the first tested one, else the first."""
    methods = cook_methods(recipe)
    return next((m for m in methods if any(is_tested(s) for s in m)), methods[0])


def cookware_names(method: list[dict], vocab: dict, lang: str) -> str:
    ids = dict.fromkeys(stage["cookware"] for stage in method)
    return " + ".join(vocab["cookware"][cookware][lang] for cookware in ids)


def method_label(method: list[dict], recipe: dict, vocab: dict, lang: str) -> str:
    """The method's cookware, plus its stage names when another method uses the same cookware."""
    label = cookware_names(method, vocab, lang)
    if [cookware_names(m, vocab, lang) for m in cook_methods(recipe)].count(label) == 1:
        return label
    names = " → ".join(stage_name(stage, lang) for stage in method)
    return f"{label}（{names}）" if lang == "zh" else f"{label} ({names})"


def stage_name(stage: dict, lang: str) -> str:
    return stage["name"][lang] if "name" in stage else STAGE_KINDS[stage["kind"]][lang]


def format_score(score: float) -> str:
    return f"{score:g}"


def amount_tag(ingredient: dict, vocab: dict, lang: str) -> str:
    name = vocab["ingredients"][ingredient["id"]][lang]
    return f'<span class="q"><b>{e(ingredient["amount"][lang])}</b><wbr>{e(name)}</span>'


def render_text(text: str, recipe: dict, vocab: dict, lang: str) -> str:
    by_id = {item["id"]: item for item in recipe["ingredients"]}
    return REF.sub(lambda m: amount_tag(by_id[m.group(1)], vocab, lang), e(text))


def page(lang: str, title: str, css: str, alternate: str, home: str, body: str) -> str:
    ui = UI[lang]
    other = "en" if lang == "zh" else "zh"
    return f"""<!doctype html>
<html lang="{HTML_LANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<link rel="alternate" hreflang="{HTML_LANG[other]}" href="{alternate}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&amp;family=Inter:wght@400;600&amp;family=Space+Mono:wght@700&amp;display=swap">
<link rel="stylesheet" href="{css}">
</head>
<body>
<nav class="top">
<a href="{home}">{e(ui["all"])}</a>
<a class="lang" href="{alternate}" hreflang="{HTML_LANG[other]}" lang="{HTML_LANG[other]}">{e(ui["switch"])}</a>
</nav>
<main>
{body}
</main>
</body>
</html>
"""


def dish_body(recipe: dict, vocab: dict, lang: str) -> str:
    ui = UI[lang]
    shown = shown_method(recipe)
    meta = [recipe["category"][lang], recipe["servings"][lang]]
    total_min = next((s["total_min"] for s in shown if "total_min" in s), None)
    if total_min is not None:
        meta.append(ui["minutes"].format(n=total_min))
    meta_html = " · ".join(e(item) for item in meta)
    if "best" in recipe:
        best = recipe["best"]
        url = f"{REPO_URL}/blob/main/recipes/{recipe['id']}/attempts/{best['attempt']}.md"
        meta_html += f' · <a href="{url}">{e(ui["best"].format(score=format_score(best["score"])))}</a>'
    else:
        meta_html += f" · {e(ui['not_made'])}"

    pills = []
    for item in recipe["ingredients"]:
        classes = "q" + ("" if item.get("tested") else " untested")
        extra = f' <i>{e(ui["optional"])}</i>' if item.get("optional") else ""
        name = vocab["ingredients"][item["id"]][lang]
        pills.append(f'<li class="{classes}"><b>{e(item["amount"][lang])}</b><wbr>{e(name)}{extra}</li>')

    groups = []
    for stage in recipe["stages"]:
        if method_id(stage) not in (None, method_id(shown[0])):
            continue
        cards = []
        for step in stage["steps"]:
            tested = step.get("tested")
            badge = "" if tested else f'<span class="badge">{e(ui["untested"])}</span>'
            timer = ""
            if "timer_min" in step:
                timer = f'<span class="timer">{e(ui["timer"].format(n=step["timer_min"]))}</span>'
            cards.append(
                f'<li class="c{"" if tested else " untested"}">{badge}'
                f'<p>{render_text(step["text"][lang], recipe, vocab, lang)}</p>{timer}</li>'
            )
        label = stage_name(stage, lang)
        if stage["kind"] == "cook":
            label = f"{label} · {vocab['cookware'][stage['cookware']][lang]}"
        groups.append(
            f'<section class="grp k-{stage["kind"]}"><h2 class="bar">{e(label)}</h2>'
            f'<ol class="steps">{"".join(cards)}</ol></section>'
        )

    others = [m for m in cook_methods(recipe) if m[0] is not shown[0]]
    other_html = ""
    if others:
        all_untested = not any(is_tested(s) for m in others for s in m)
        lead = ui["other_ways"] if all_untested else ui["other_ways_tested"]
        names = "、".join if lang == "zh" else ", ".join
        listed = names(method_label(m, recipe, vocab, lang) for m in others)
        other_html = f'<p class="others">{e(lead)}{e(listed)}</p>'

    tips_html = ""
    if recipe.get("tips"):
        items = "".join(
            f'<li class="{"" if tip.get("tested") else "untested"}">{e(tip["text"][lang])}'
            + ("" if tip.get("tested") else f' <span class="badge">{e(ui["untested"])}</span>')
            + "</li>"
            for tip in recipe["tips"]
        )
        tips_html = f'<section class="notes"><h2>{e(ui["tips"])}</h2><ul>{items}</ul></section>'

    next_html = ""
    if recipe.get("next_attempt"):
        items = "".join(f"<li>{e(item)}</li>" for item in recipe["next_attempt"])
        next_html = f'<section class="notes"><h2>{e(ui["next"])}</h2><ul lang="zh-Hant">{items}</ul></section>'

    return f"""<header class="head">
<p class="meta">{meta_html}</p>
<h1>{e(recipe["name"][lang])}</h1>
<p class="desc">{e(recipe["description"][lang])}</p>
<h2 class="sr">{e(ui["ingredients"])}</h2>
<ul class="pills">{"".join(pills)}</ul>
</header>
<div class="stages">{"".join(groups)}</div>
{other_html}
{tips_html}
{next_html}"""


def index_body(recipes: list[dict], vocab: dict, lang: str) -> str:
    ui = UI[lang]
    cards = []
    for recipe in recipes:
        bits = [recipe["category"][lang], cookware_names(shown_method(recipe), vocab, lang)]
        if "best" in recipe:
            bits.append(ui["best"].format(score=format_score(recipe["best"]["score"])))
        else:
            bits.append(ui["not_made"])
        cards.append(
            f'<li><a class="dish" href="{recipe["id"]}/">'
            f'<span class="meta">{e(" · ".join(bits))}</span>'
            f'<strong>{e(recipe["name"][lang])}</strong>'
            f'<span class="desc">{e(recipe["description"][lang])}</span></a></li>'
        )
    return f"""<header class="head">
<p class="meta">{e(ui["count"].format(n=len(recipes)))}</p>
<h1>{e(ui["site"])}</h1>
</header>
<ul class="dishes">{"".join(cards)}</ul>"""


def build(out: Path, vocab: dict, recipes: list[dict]) -> None:
    # build replaces the whole folder, so only ever delete an earlier build
    # (it has .nojekyll) or an empty folder, never the repo or anything in it.
    if out == ROOT or out in ROOT.parents or (out.exists() and not out.is_dir()):
        raise SystemExit(f"refusing to build into {out}: pick a new folder such as _site")
    if out.exists() and any(out.iterdir()):
        if not (out / ".nojekyll").is_file():
            raise SystemExit(f"refusing to replace {out}: it isn't an earlier build (no .nojekyll)")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy(SITE_ASSETS / "style.css", out / "style.css")
    (out / ".nojekyll").write_text("")

    # zh-Hant at the root, English under en/.
    (out / "index.html").write_text(
        page("zh", UI["zh"]["site"], "style.css", "en/", "./", index_body(recipes, vocab, "zh")), encoding="utf-8"
    )
    (out / "en").mkdir()
    (out / "en" / "index.html").write_text(
        page("en", UI["en"]["site"], "../style.css", "../", "./", index_body(recipes, vocab, "en")), encoding="utf-8"
    )
    for recipe in recipes:
        dish = recipe["id"]
        for lang, folder, css, alternate in (
            ("zh", out / dish, "../style.css", f"../en/{dish}/"),
            ("en", out / "en" / dish, "../../style.css", f"../../{dish}/"),
        ):
            folder.mkdir(parents=True)
            title = f"{recipe['name'][lang]} · {UI[lang]['site']}"
            (folder / "index.html").write_text(
                page(lang, title, css, alternate, "../", dish_body(recipe, vocab, lang)), encoding="utf-8"
            )


# ---------------------------------------------------------------- command line


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the recipes and build the recipe site.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate vocab.toml and every recipe.toml")
    build_cmd = commands.add_parser("build", help="check, then write the static site")
    build_cmd.add_argument("--out", type=Path, default=ROOT / "_site", help="output folder (default: _site)")
    args = parser.parse_args()

    vocab, recipes, problems = load_all()
    if problems.items:
        print(f"{len(problems.items)} problem(s):", file=sys.stderr)
        for item in problems.items:
            print(f"  {item}", file=sys.stderr)
        return 1

    if args.command == "check":
        print(f"OK: {len(recipes)} recipe(s) and vocab.toml")
        return 0

    out = args.out.resolve()
    build(out, vocab, recipes)
    print(f"Built {len(recipes)} recipe(s) into {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
