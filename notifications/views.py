from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import Notification, PreferenceNotification
from .serializers import (
    NotificationSerializer, PreferenceNotificationSerializer,
    NotificationStatsSerializer
)
from users.models import User


class NotificationViewSet(ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Notification.objects.all() 
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['date_creation', 'priorite']
    ordering = ['-date_creation']
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset() 
        queryset = Notification.objects.filter(utilisateur=user)
        
        # Filtres
        type_notif = self.request.query_params.get('type')
        if type_notif:
            queryset = queryset.filter(type_notification=type_notif)
        
        non_lues = self.request.query_params.get('non_lues')
        if non_lues and non_lues.lower() == 'true':
            queryset = queryset.filter(est_lue=False)
        
        derniers_jours = self.request.query_params.get('derniers_jours')
        if derniers_jours:
            try:
                jours = int(derniers_jours)
                date_limit = timezone.now() - timedelta(days=jours)
                queryset = queryset.filter(date_creation__gte=date_limit)
            except ValueError:
                pass
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(utilisateur=self.request.user)
    
    @action(detail=True, methods=['post'])
    def marquer_lue(self, request, pk=None):
        """Marquer une notification comme lue"""
        notification = self.get_object()
        notification.marquer_comme_lue()
        return Response({'message': 'Notification marquée comme lue'})
    
    @action(detail=False, methods=['post'])
    def marquer_toutes_lues(self, request):
        """Marquer toutes les notifications comme lues"""
        user = request.user
        Notification.objects.filter(
            utilisateur=user,
            est_lue=False
        ).update(est_lue=True, date_lecture=timezone.now())
        
        return Response({'message': 'Toutes les notifications ont été marquées comme lues'})
    
    @action(detail=False, methods=['get'])
    def statistiques(self, request):
        """Statistiques des notifications"""
        user = request.user
        
        total = Notification.objects.filter(utilisateur=user).count()
        non_lues = Notification.objects.filter(utilisateur=user, est_lue=False).count()
        
        # Par type
        par_type = Notification.objects.filter(
            utilisateur=user
        ).values('type_notification').annotate(
            count=Count('id')
        )
        
        # Par priorité
        par_priorite = Notification.objects.filter(
            utilisateur=user
        ).values('priorite').annotate(
            count=Count('id')
        )
        
        stats = {
            'total': total,
            'non_lues': non_lues,
            'par_type': {item['type_notification']: item['count'] for item in par_type},
            'par_priorite': {item['priorite']: item['count'] for item in par_priorite},
        }
        
        serializer = NotificationStatsSerializer(stats)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def derniers_types(self, request):
        """Types de notifications disponibles"""
        types = Notification.TypeNotification.choices
        return Response([{'value': t[0], 'label': t[1]} for t in types])


class PreferenceNotificationView(generics.RetrieveUpdateAPIView):
    serializer_class = PreferenceNotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        user = self.request.user
        preference, created = PreferenceNotification.objects.get_or_create(
            utilisateur=user,
            defaults={
                'utilisateur': user,
            }
        )
        return preference


class NotificationRappelView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Créer un rappel personnalisé"""
        user = request.user
        
        titre = request.data.get('titre')
        message = request.data.get('message')
        date_rappel = request.data.get('date_rappel')
        type_rappel = request.data.get('type_rappel', 'rappel')
        
        if not titre or not message or not date_rappel:
            return Response(
                {'error': 'Titre, message et date de rappel sont obligatoires'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            date_rappel_dt = timezone.datetime.fromisoformat(date_rappel.replace('Z', '+00:00'))
        except:
            return Response(
                {'error': 'Format de date invalide'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Créer la notification pour le rappel
        notification = Notification.creer_notification(
            utilisateur=user,
            type_notif=type_rappel,
            titre=titre,
            message=message,
            priorite='normale',
            date_envoi=date_rappel_dt,
            donnees={'type': 'rappel_personnalise'}
        )
        
        return Response({
            'message': 'Rappel créé avec succès',
            'notification': NotificationSerializer(notification).data
        })


# Service de notifications
class NotificationService:
    @staticmethod
    def notify_nouvelle_offre(offre):
        """Notifier les patients d'une nouvelle offre"""
        from users.models import User
        
        patients = User.objects.filter(role='patient', est_actif=True)
        
        for patient in patients:
            Notification.creer_notification(
                utilisateur=patient,
                type_notif='nouvelle_offre',
                titre=f'Nouvelle offre : {offre.titre_poste}',
                message=f"L'entreprise {offre.entreprise.nom_entreprise} a publié une nouvelle offre : {offre.titre_poste}",
                lien_type='offre',
                lien_id=offre.id,
                lien_url=f'/offres/{offre.id}',
                priorite='normale',
                icone='briefcase',
                couleur='blue'
            )
    
    @staticmethod
    def notify_statut_candidature(candidature):
        """Notifier un candidat du changement de statut de sa candidature"""
        statut_display = candidature.get_statut_display()
        
        Notification.creer_notification(
            utilisateur=candidature.professionnel,
            type_notif='statut_candidature',
            titre=f'Statut de candidature mis à jour',
            message=f"Votre candidature pour '{candidature.offre.titre_poste}' est maintenant '{statut_display}'",
            lien_type='candidature',
            lien_id=candidature.id,
            lien_url=f'/candidatures/{candidature.id}',
            priorite='elevee' if candidature.statut in ['entretien', 'acceptee'] else 'normale',
            icone='mail',
            couleur='green' if candidature.statut == 'acceptee' else 'orange'
        )
    
    @staticmethod
    def notify_nouveau_programme(attribution):
        """Notifier un patient d'un nouveau programme attribué"""
        Notification.creer_notification(
            utilisateur=attribution.patient,
            type_notif='nouveau_programme',
            titre='Nouveau programme de rééducation',
            message=f"Votre thérapeute {attribution.therapeute.nom_complet} vous a attribué un nouveau programme : {attribution.programme.titre}",
            lien_type='programme',
            lien_id=attribution.programme.id,
            lien_url=f'/programmes/{attribution.programme.id}',
            priorite='elevee',
            icone='activity',
            couleur='purple'
        )
    
    @staticmethod
    def notify_rappel_exercice(patient, exercice, attribution):
        """Rappeler à un patient de faire un exercice"""
        Notification.creer_notification(
            utilisateur=patient,
            type_notif='exercice_a_faire',
            titre='Rappel : exercice à faire',
            message=f"N'oubliez pas de faire l'exercice : {exercice.titre}",
            lien_type='exercice',
            lien_id=exercice.id,
            lien_url=f'/exercices/{exercice.id}',
            priorite='normale',
            icone='bell',
            couleur='yellow',
            donnees={
                'exercice_id': str(exercice.id),
                'attribution_id': str(attribution.id)
            }
        )