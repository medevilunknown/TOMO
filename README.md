![Tomo tiger and mammoth](assets/tomo.jpg)

# TOMO

A community directory of GitHub projects, AI skills, tools and techniques. Start with what you want to make. Follow a link to the original project or let your assistant find a relevant workflow.

[Directory](#directory) · [Connect your AI](#connect-your-ai) · [65 recipes and setups](skills/tomo/catalog.json) · [8 playbooks](skills/tomo/harnesses.json) · [Contribute](CONTRIBUTING.md)

## Directory

### Skills and agents

- [anthropics/skills](https://github.com/anthropics/skills) — Study reusable agent instructions
- [openai/skills](https://github.com/openai/skills) — Find Codex skills
- [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) — Discover MCP integrations
- [upstash/context7](https://github.com/upstash/context7) — Look up library documentation

### Development and research

- [medevilunknown/revim](https://github.com/medevilunknown/revim) — Explore a codebase visually
- [D4Vinci/Scrapling](https://github.com/D4Vinci/Scrapling) — Extract structured information from permitted web pages
- [sindresorhus/awesome](https://github.com/sindresorhus/awesome) — Find specialist resource lists
- [ossf/scorecard](https://github.com/ossf/scorecard) — Review open source project security practices

### Games and interfaces

- [godotengine/godot](https://github.com/godotengine/godot) — Build 2D and 3D games
- [mrdoob/three.js](https://github.com/mrdoob/three.js) — Render 3D scenes in a browser
- [motiondivision/motion](https://github.com/motiondivision/motion) — Animate interface transitions
- [greensock/GSAP](https://github.com/greensock/GSAP) — Sequence complex web animations

### Models and creative tools

- [huggingface/transformers](https://github.com/huggingface/transformers) — Work with pretrained models
- [huggingface/diffusers](https://github.com/huggingface/diffusers) — Explore image and video diffusion pipelines
- [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) — Build visual generation workflows
- [remotion-dev/remotion](https://github.com/remotion-dev/remotion) — Compose videos with React

Explore Hugging Face [Models](https://huggingface.co/models), [Datasets](https://huggingface.co/datasets) and [Spaces](https://huggingface.co/spaces).

These are discovery links. Check current upstream licenses, requirements and permissions before installing anything.

## Connect your AI

Clone the repository and point a file-aware assistant at [SKILL.md](skills/tomo/SKILL.md). For hosts supporting local skills, import the entire skills/tomo folder. One entry point gives the assistant access to the [repository index](skills/tomo/repos.json), recipes and playbooks. External projects remain separate.

> Use Tomo to improve a weak hammer strike in Godot. Find the relevant project and explain how to compare two versions with the same damage.

From a terminal with Git and Python 3.9+ installed, try these commands.

~~~sh
git clone https://github.com/medevilunknown/TOMO.git
cd TOMO
python3 skills/tomo/tomo.py repos "3D browser"
python3 skills/tomo/tomo.py search "hits feel weak"
python3 skills/tomo/tomo.py harnesses
python3 skills/tomo/tomo.py draft my-skill
~~~

For the optional offline recipe browser run `python3 export.py` and open Explorer.html locally.

## Share a discovery

[Suggest a resource](https://github.com/medevilunknown/TOMO/issues/new) or [submit a change](CONTRIBUTING.md). Include a task someone would actually search for. A reel showing a better hammer strike can become a recipe for hit stop, with a controlled comparison and creator credit.

This personal project is in development. The project license is pending. Live indexing and automated imports are planned.
