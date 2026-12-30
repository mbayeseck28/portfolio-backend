from django.contrib import admin

from apps.contact.models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at", "read", "notification_sent_at")
    list_filter = ("read", ("notification_sent_at", admin.EmptyFieldListFilter))
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("name", "email", "subject", "message", "created_at", "notification_sent_at")
    list_editable = ("read",)
