from django.contrib import admin
from .models import UploadedFile, AuditLog

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ('id', 'filename', 'user', 'uploaded_at')
    search_fields = ('filename', 'user__username')

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'action', 'file', 'timestamp')
    search_fields = ('user__username', 'action', 'file__filename')
