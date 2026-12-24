from django.contrib import admin

from .models import Note
from .services import create_note, delete_note, update_note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "slug",
        "created_at",
        "updated_at",
        "deleted_at",
        "created_by",
        "updated_by",
    )
    search_fields = ("title", "slug")
    readonly_fields = ("created_at", "updated_at", "deleted_at", "created_by", "updated_by")

    def get_queryset(self, request):
        return Note.all_objects.all()

    def save_model(self, request, obj, form, change):
        if change:
            update_note(obj, title=obj.title, slug=obj.slug, actor=request.user)
            return
        created = create_note(title=obj.title, slug=obj.slug, actor=request.user)
        obj.pk = created.pk
        obj.created_at = created.created_at
        obj.updated_at = created.updated_at
        obj.created_by = created.created_by
        obj.updated_by = created.updated_by

    def delete_model(self, request, obj):
        delete_note(obj)

    def delete_queryset(self, request, queryset):
        for note in queryset:
            delete_note(note)
