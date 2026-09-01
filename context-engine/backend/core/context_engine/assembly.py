"""4.8 Assembly — renders the final PROJECT_CONTEXT.md-style markdown."""

from backend.core.context_engine.items import ContextItem


def assemble_markdown(project: dict, tier0_extra: dict, included: list[ContextItem],
                       request_text: str) -> str:
    lines = [f"# Project Context: {project['name']} ({project['project_id']})", ""]
    if project.get("description"):
        lines += [project["description"], ""]
    if project.get("goals"):
        lines += [f"**Goals:** {project['goals']}", ""]
    if project.get("current_phase"):
        lines += [f"**Current phase:** {project['current_phase']}", ""]
    if tier0_extra.get("tech_stack"):
        lines += ["**Tech stack:** " + ", ".join(tier0_extra["tech_stack"]), ""]

    lines += [f"## Request", request_text, ""]

    by_table = {}
    for item in included:
        by_table.setdefault(item.table, []).append(item)

    section_titles = {
        "decisions": "## Relevant Decisions",
        "tasks": "## Relevant Tasks",
        "bugs": "## Relevant Bugs",
        "requirements": "## Relevant Requirements",
        "memories": "## Relevant Notes",
        "files": "## Relevant Files",
    }
    for table, title in section_titles.items():
        table_items = by_table.get(table)
        if not table_items:
            continue
        lines.append(title)
        for item in table_items:
            marker = " *(pinned)*" if item.pinned else ""
            lines.append(f"- **{item.label}**{marker}: {item.text}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"
