from django.db import migrations, models
from django.utils.text import slugify


def fill_slugs(apps, schema_editor):
    Note = apps.get_model("notes", "Note")
    for note in Note.objects.all():
        note.slug = slugify(note.title) or f"note-{note.pk}"
        note.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [
        ("notes", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="note",
            name="slug",
            field=models.SlugField(default="", max_length=140),
            preserve_default=False,
        ),
        migrations.RunPython(fill_slugs, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="note",
            constraint=models.UniqueConstraint(
                condition=models.Q(("deleted_at__isnull", True)),
                fields=("slug",),
                name="notes_slug_alive",
            ),
        ),
    ]
