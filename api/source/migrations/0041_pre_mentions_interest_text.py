from django.db import migrations


def flatten_participant(participant: dict) -> bool:
    """Move the first interest's text to `interest_text`; drop `interests`.

    Returns whether the participant changed, so a second run is a no-op.
    """
    if "interests" not in participant:
        return False
    interests = participant.pop("interests") or []
    first = interests[0] if interests else {}
    text = first.get("text") if isinstance(first, dict) else None
    participant["interest_text"] = text or ""
    return True


def flatten_pre_mentions(pre_mentions: list) -> int:
    """Rewrite one note's `pre_mentions` in place; count what changed.

    Old-shape mentions without `participants` are left as they are.
    """
    changed = 0
    for mention in pre_mentions or []:
        if not isinstance(mention, dict):
            continue
        for participant in mention.get("participants") or []:
            if isinstance(participant, dict):
                changed += flatten_participant(participant)
    return changed


def forwards(apps, schema_editor):
    Note = apps.get_model("source", "Note")
    notes = Note.objects.filter(pre_mentions__isnull=False)\
        .only("id", "pre_mentions")
    for note in notes.iterator(chunk_size=200):
        if flatten_pre_mentions(note.pre_mentions):
            Note.objects.filter(pk=note.pk)\
                .update(pre_mentions=note.pre_mentions)


class Migration(migrations.Migration):

    # The Interest model was retired: the dashboard reads the AI text
    # of each pre-captured participant from `interest_text` now.
    dependencies = [
        ("source", "0040_article_pre_capture_meta"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
