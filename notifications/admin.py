from django.contrib import admin
from .models import Notification, PreferenceNotification

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('titre', 'utilisateur', 'type_notification', 'priorite', 'est_lue', 'date_creation')
    list_filter = ('type_notification', 'priorite', 'est_lue')
    search_fields = ('titre', 'message', 'utilisateur__email')
    readonly_fields = ('date_creation', 'date_envoi', 'date_lecture')

@admin.register(PreferenceNotification)
class PreferenceNotificationAdmin(admin.ModelAdmin):
    list_display = ('utilisateur', 'notifications_desactivees', 'frequence_rappels')
    search_fields = ('utilisateur__email',)