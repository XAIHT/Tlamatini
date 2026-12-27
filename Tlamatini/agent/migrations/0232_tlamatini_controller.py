"""Tlamatini-Controller: its agent row, its chat tool row and two catalog cards."""

from django.db import migrations

AGENT = "Tlamatini-Controller"
TOOL = "Chat-Agent-Tlamatini-Controller"

# (category, sort_rank, text)
PROMPTS = (
    ("getting_started", 45, (
        "**Check my credits and checkboxes**\n"
        "Use chat_agent_tlamatini_controller in one call. Read the Usage credits, then read the state of this page.\n"
        "Change nothing.\n"
        "Report the credits available, when they refill, and which checkboxes are on.\n"
        "End with END-RESPONSE."
    )),
    ("getting_started", 46, (
        "**Change my reasoning model if I have credits**\n"
        "[[ New model — OPTIONAL, default: only tell me the current one ]]\n"
        "[[ Credits needed — OPTIONAL, default: 100 ]]\n"
        "Use the default of anything left unfilled. Do not ask.\n"
        "Use chat_agent_tlamatini_controller in one call. Read the Usage credits.\n"
        "Then read the Chained reasoning model in Config > Models.\n"
        "Set the new model only if I wrote one and I have more credits than needed. Change nothing else.\n"
        "Report the credits, the model before and the model now. If something was not done, say why.\n"
        "End with END-RESPONSE."
    )),
)


def seed(apps, schema_editor):
    """Always switched on, in Compact mode too: this agent is never gated (compact_mode.ALWAYS_ON_*)."""
    for model, label in (("Agent", AGENT), ("Tool", TOOL)):
        table = apps.get_model("agent", model)
        prefix = model.lower()
        rows = table.objects.filter(**{prefix + "Description": label})
        if rows.exists():
            rows.update(**{prefix + "Content": "true"})
            continue
        primary_key = "id" + model
        number = (table.objects.order_by("-" + primary_key).values_list(primary_key, flat=True).first() or 0) + 1
        table.objects.create(**{
            primary_key: number,
            prefix + "Name": f"{prefix}-{number}",
            prefix + "Description": label,
            prefix + "Content": "true",
        })

    prompts = apps.get_model("agent", "Prompt")
    for category, rank, content in PROMPTS:
        if prompts.objects.filter(promptContent=content).exists():
            continue
        number = (prompts.objects.order_by("-idPrompt").values_list("idPrompt", flat=True).first() or 0) + 1
        prompts.objects.create(idPrompt=number, promptName=f"prompt-{number}",
                               promptContent=content, category=category, sort_rank=rank)


def unseed(apps, schema_editor):
    apps.get_model("agent", "Agent").objects.filter(agentDescription=AGENT).delete()
    apps.get_model("agent", "Tool").objects.filter(toolDescription=TOOL).delete()
    apps.get_model("agent", "Prompt").objects.filter(
        promptContent__in=[content for _, _, content in PROMPTS],
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("agent", "0231_ui_preferences")]
    operations = [migrations.RunPython(seed, unseed)]
