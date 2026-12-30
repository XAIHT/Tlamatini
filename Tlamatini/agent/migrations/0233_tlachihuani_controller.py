"""Tlachihuani-Controller: its agent row, its chat tool row and three catalog cards."""

from django.db import migrations

AGENT = "Tlachihuani-Controller"
TOOL = "Chat-Agent-Tlachihuani-Controller"

# (category, sort_rank, text). All three only read or prepare: nothing starts by itself.
PROMPTS = (
    ("getting_started", 47, (
        "**Connect my phone, step by step**\n"
        "Use chat_agent_tlachihuani_controller in one call: check phone.\n"
        "Then tell me the first thing that is missing, in simple words. One instruction only.\n"
        "Wait for me to say \"ready\" before you give me the next one.\n"
        "Never ask me for a password or a key.\n"
        "End with END-RESPONSE."
    )),
    ("getting_started", 48, (
        "**Prepare a hand gesture**\n"
        "[[ What the gesture must do — OPTIONAL, default: close the active window ]]\n"
        "[[ How I want to move my hand — OPTIONAL, default: open hand, then closed fist, with the left hand ]]\n"
        "Use the default of anything left unfilled. Do not ask.\n"
        "Use chat_agent_tlachihuani_controller in one call. Read guide gestures, then create the gesture and save it.\n"
        "Leave it switched off. Tell me its name, its stages and how to try it in Practice.\n"
        "End with END-RESPONSE."
    )),
    ("getting_started", 49, (
        "**What can Tlachihuani do on this computer?**\n"
        "Use chat_agent_tlachihuani_controller in one call: status, then list abilities. Change nothing.\n"
        "Tell me in few words which parts are running, and five things I could ask you to do with them.\n"
        "End with END-RESPONSE."
    )),
)


def _compact(apps):
    """In Compact mode a new row starts unticked, like every other new agent."""
    return apps.get_model("agent", "CompactState").objects.filter(pk=1, active=True).exists()


def seed(apps, schema_editor):
    flag = "false" if _compact(apps) else "true"
    for model, label in (("Agent", AGENT), ("Tool", TOOL)):
        table = apps.get_model("agent", model)
        prefix = model.lower()
        if table.objects.filter(**{prefix + "Description": label}).exists():
            continue
        primary_key = "id" + model
        number = (table.objects.order_by("-" + primary_key).values_list(primary_key, flat=True).first() or 0) + 1
        table.objects.create(**{
            primary_key: number,
            prefix + "Name": f"{prefix}-{number}",
            prefix + "Description": label,
            prefix + "Content": flag,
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
    dependencies = [("agent", "0232_tlamatini_controller")]
    operations = [migrations.RunPython(seed, unseed)]
