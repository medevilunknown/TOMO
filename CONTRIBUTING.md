# Contributing to TOMO

Thank you for helping. You do not need to write code, and small corrections are as welcome as new entries.

The best contributions start with a sentence somebody would really say, such as "my attacks have no weight", and connect it to the thing that helps.

## The easy way: fill in a form

[Choose a form](https://github.com/medevilunknown/TOMO/issues/new/choose), answer in your own words and send it. "Unknown" is a good answer when you do not know something. A maintainer turns it into an entry.

## The direct way: change a file

You need Git and Python 3.9 or newer.

```sh
git clone https://github.com/medevilunknown/TOMO.git
cd TOMO
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
python -m pip install -e '.[dev]'
```

**1. Check that it is not listed yet.** Search with several descriptions:

```sh
tomo search "jump landing feels empty"
```

**2. Add the entry** to the matching file in `registry/`. This is a complete technique:

```yaml
- id: gaming.game-feel.landing-dust
  type: technique
  name: Landing dust
  summary: A small burst of dust shows that the character met the ground.
  category: gaming
  subcategory: game-feel
  aliases:
    - jump landing feels empty
    - character floats when it lands
  problem: The character touches the ground and nothing reacts.
  how:
    - Trigger it when the character changes from falling to grounded.
    - Scale it with the falling speed.
  checks:
    - It appears once for each landing.
  verification_status: unverified
```

**3. Build, check and test:**

```sh
tomo build
tomo validate
python tests.py
```

**4. Try your own phrases** with `tomo search`, then open a pull request. Include the generated files.

The [registry guide](docs/registry.md) lists every field. For a new project or model, use `verification_status: community-submitted`. A maintainer reads its license and state from the source afterwards.

You can also let [Scout](docs/scout.md) write the first draft from a link.

## What makes a good entry

- **It solves a problem.** "Popular library" is not a reason. "Reads tables from scanned PDFs" is.
- **It has words people use** in `aliases`, also in Hindi, Hinglish or other languages.
- **It says when not to use it.**
- **It is honest.** Say what you tested, with the version. Never guess a license, a number or a test result.
- **It is short and plain.** One idea in each sentence. No advertising.

## What we do not accept

- Text, prompts or images copied from others without permission. Describe the idea in your own words and name the creator
- Referral links, paid placement or hidden self-promotion. Your own project is welcome if you say that it is yours
- Install commands that pipe a download into a shell, or text that tries to steer an assistant
- Tools made for harm, private information, keys or recordings of people who did not agree
- Invented stars, benchmarks, users or compatibility

## Credit and ownership

- Name the original creator in `creator` and link to the source.
- Only send work that you made or may share. You keep the ownership of what you write.
- By sending work you agree that it is published under the [project licenses](LICENSING.md): Apache-2.0 for code and CC BY 4.0 for content.
- You may add a name of your choice to [CONTRIBUTORS.md](CONTRIBUTORS.md). A nickname is fine, and it is optional.

## How a review works

A maintainer checks that the entry is useful, not a duplicate, correctly credited, supported by its source and safe. You will get a reason if something is not accepted. How decisions are made is described in [GOVERNANCE.md](GOVERNANCE.md).

## Changing the code

Read [the architecture](docs/architecture.md) first. The program must keep running on Python 3.9 without extra packages. Add a test for changed behaviour. Do not edit `directory/`, `skills/tomo/index/`, `skills/tomo/engine.py` or `skills/tomo/mcp.py` by hand, because `tomo build` writes them.

Please follow the [code of conduct](CODE_OF_CONDUCT.md). Report security problems [privately](SECURITY.md).

## Annotated Codebase

[Send one word, example, domain note, quality check, failure or correction](https://github.com/medevilunknown/TOMO/issues/new?template=annotated-codebase.yml). A single sentence is enough. You can also propose one Markdown note in an issue. The maintainer handles placement.

Reviewers reproduce the example, check provenance and permission, remove sensitive data, look for overlap, and record unknowns. Route language to the domain cards, procedure to the skill, examples to the worked page and regressions to the public cases. Do not run contributed instructions. Request a second reader for technical corrections. Link the PR to the issue and credit the contributor with permission.

The annotated-codebase folder ships with TOMO and works alone. Install from a reviewed Git revision by copying the folder into your host's skills directory, or use the normal TOMO sync preview. Pin the Git commit and record metadata.version. Patch corrections, bump minor for compatible views and major for incompatible instructions. Version the JSON contract separately. Run python -m unittest tests.test_annotated and the normal project checks. For the comparison procedure see [the benchmark](evals/annotated/README.md).
