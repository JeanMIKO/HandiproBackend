from rest_framework import serializers
from .models import Notification, PreferenceNotification
from users.serializers import UserSerializer


class NotificationSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source='utilisateur.nom_complet', read_only=True)
    type_notification_display = serializers.CharField(source='get_type_notification_display', read_only=True)
    priorite_display = serializers.CharField(source='get_priorite_display', read_only=True)
    
    # Formatage des dates
    date_creation_formatted = serializers.SerializerMethodField()
    date_envoi_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = [
            'id', 'utilisateur', 'date_creation', 'date_envoi',
            'est_envoyee'
        ]
    
    def get_date_creation_formatted(self, obj):
        return obj.date_creation.strftime('%d/%m/%Y %H:%M')
    
    def get_date_envoi_formatted(self, obj):
        return obj.date_envoi.strftime('%d/%m/%Y %H:%M')


class PreferenceNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PreferenceNotification
        fields = '__all__'
        read_only_fields = ['utilisateur', 'date_modification']


class NotificationStatsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    non_lues = serializers.IntegerField()
    par_type = serializers.DictField()
    par_priorite = serializers.DictField()