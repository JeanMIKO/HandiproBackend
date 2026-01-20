import uuid
from django.db import models
from django.utils import timezone
from users.models import User


class Notification(models.Model):
    class TypeNotification(models.TextChoices):
        SYSTEME = 'systeme', 'Notification système'
        REEDUCATION = 'reeducation', 'Notification rééducation'
        EMPLOI = 'emploi', 'Notification emploi'
        MESSAGE = 'message', 'Message personnel'
        RAPPEL = 'rappel', 'Rappel'
        ALERTE = 'alerte', 'Alerte'
        NOUVELLE_OFFRE = 'nouvelle_offre', 'Nouvelle offre'
        STATUT_CANDIDATURE = 'statut_candidature', 'Changement statut candidature'
        NOUVEAU_PROGRAMME = 'nouveau_programme', 'Nouveau programme attribué'
        EXERCICE_A_FAIRE = 'exercice_a_faire', 'Exercice à faire'
        
    class PrioriteNotification(models.TextChoices):
        BASSE = 'basse', 'Basse'
        NORMALE = 'normale', 'Normale'
        ELEVEE = 'elevee', 'Élevée'
        URGENTE = 'urgente', 'Urgente'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    
    type_notification = models.CharField(
        max_length=50,
        choices=TypeNotification.choices,
        verbose_name='Type de notification'
    )
    priorite = models.CharField(
        max_length=20,
        choices=PrioriteNotification.choices,
        default=PrioriteNotification.NORMALE,
        verbose_name='Priorité'
    )
    
    titre = models.CharField(max_length=200, verbose_name='Titre')
    message = models.TextField(verbose_name='Message')
    
    # Données supplémentaires (JSON)
    donnees = models.JSONField(default=dict, verbose_name='Données supplémentaires')
    
    # Liens vers d'autres entités
    lien_type = models.CharField(max_length=50, blank=True, verbose_name='Type de lien')
    lien_id = models.UUIDField(null=True, blank=True, verbose_name='ID du lien')
    lien_url = models.CharField(max_length=500, blank=True, verbose_name='URL du lien')
    
    # Dates
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')
    date_envoi = models.DateTimeField(default=timezone.now, verbose_name='Date d\'envoi')
    date_lecture = models.DateTimeField(null=True, blank=True, verbose_name='Date de lecture')
    
    # Statut
    est_lue = models.BooleanField(default=False, verbose_name='Notification lue')
    est_envoyee = models.BooleanField(default=True, verbose_name='Notification envoyée')
    
    # Métadonnées
    icone = models.CharField(max_length=100, blank=True, verbose_name='Icône')
    couleur = models.CharField(max_length=50, blank=True, verbose_name='Couleur')
    
    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['utilisateur', 'est_lue']),
            models.Index(fields=['type_notification']),
            models.Index(fields=['date_creation']),
        ]
    
    def __str__(self):
        return f"{self.titre} - {self.utilisateur.nom_complet}"
    
    def marquer_comme_lue(self):
        if not self.est_lue:
            self.est_lue = True
            self.date_lecture = timezone.now()
            self.save(update_fields=['est_lue', 'date_lecture'])
    
    @classmethod
    def creer_notification(cls, utilisateur, type_notif, titre, message, **kwargs):
        """Méthode utilitaire pour créer des notifications"""
        return cls.objects.create(
            utilisateur=utilisateur,
            type_notification=type_notif,
            titre=titre,
            message=message,
            donnees=kwargs.get('donnees', {}),
            lien_type=kwargs.get('lien_type', ''),
            lien_id=kwargs.get('lien_id'),
            lien_url=kwargs.get('lien_url', ''),
            priorite=kwargs.get('priorite', 'normale'),
            icone=kwargs.get('icone', ''),
            couleur=kwargs.get('couleur', ''),
        )


class PreferenceNotification(models.Model):
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences_notifications')
    
    # Préférences par type
    email_reeducation = models.BooleanField(default=True, verbose_name='Emails rééducation')
    email_emploi = models.BooleanField(default=True, verbose_name='Emails emploi')
    email_messages = models.BooleanField(default=True, verbose_name='Emails messages')
    email_rappels = models.BooleanField(default=True, verbose_name='Emails rappels')
    email_systeme = models.BooleanField(default=True, verbose_name='Emails système')
    
    # Notifications push
    push_reeducation = models.BooleanField(default=True, verbose_name='Push rééducation')
    push_emploi = models.BooleanField(default=True, verbose_name='Push emploi')
    push_messages = models.BooleanField(default=True, verbose_name='Push messages')
    push_rappels = models.BooleanField(default=True, verbose_name='Push rappels')
    
    # Fréquence des rappels
    frequence_rappels = models.CharField(
        max_length=20,
        choices=[
            ('desactive', 'Désactivé'),
            ('quotidien', 'Quotidien'),
            ('hebdomadaire', 'Hebdomadaire'),
        ],
        default='quotidien',
        verbose_name='Fréquence des rappels'
    )
    
    # Heure préférée pour les rappels
    heure_rappels = models.TimeField(default='09:00', verbose_name='Heure des rappels')
    
    # Désactivation globale
    notifications_desactivees = models.BooleanField(
        default=False,
        verbose_name='Désactiver toutes les notifications'
    )
    
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Préférence de notification'
        verbose_name_plural = 'Préférences de notification'
    
    def __str__(self):
        return f"Préférences de {self.utilisateur.nom_complet}"