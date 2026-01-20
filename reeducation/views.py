from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied  # ✅ AJOUTÉ
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from django.db.models import Q, Count, Avg, Sum
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta
from .models import ProgrammeReeducation, Exercice, AttributionProgramme, RealisationExercice
from .serializers import (
    ProgrammeReeducationSerializer, ExerciceSerializer,
    AttributionProgrammeSerializer, RealisationExerciceSerializer,
    ProgrammeStatsSerializer, ExerciceStatsSerializer, PatientProgressionSerializer
)
from users.models import User


# ========== PROGRAMMES ==========
class ProgrammeReeducationViewSet(ModelViewSet):
    serializer_class = ProgrammeReeducationSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ProgrammeReeducation.objects.all()  # ✅ AJOUTÉ
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['titre', 'description', 'objectifs']
    ordering_fields = ['date_creation', 'niveau_difficulte', 'nombre_attributions']
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()  # ✅ MODIFIÉ
        
        # Filtres selon le rôle
        if user.role == User.Role.THERAPEUTE:
            queryset = queryset.filter(
                Q(createur=user) | Q(est_public=True)
            )
        elif user.role == User.Role.PATIENT:
            queryset = queryset.filter(est_public=True, statut='actif')
        elif user.role == User.Role.ADMIN:
            pass
        else:
            queryset = queryset.none()
        
        # Filtres supplémentaires
        niveau = self.request.query_params.get('niveau')
        if niveau:
            queryset = queryset.filter(niveau_difficulte=niveau)
        
        handicap = self.request.query_params.get('handicap')
        if handicap:
            queryset = queryset.filter(handicaps_cibles__contains=[handicap])
        
        return queryset.select_related('createur').prefetch_related('exercices')
    
    def perform_create(self, serializer):
        serializer.save(createur=self.request.user)
    
    @action(detail=True, methods=['post'])
    def increment_vues(self, request, pk=None):
        programme = self.get_object()
        programme.increment_vues()
        return Response({'message': 'Vues incrémentées'})
    
    @action(detail=False, methods=['get'])
    def mes_programmes(self, request):
        """Liste des programmes créés par l'utilisateur"""
        user = request.user
        programmes = ProgrammeReeducation.objects.filter(createur=user)
        serializer = self.get_serializer(programmes, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def programmes_publics(self, request):
        """Liste des programmes publics"""
        programmes = ProgrammeReeducation.objects.filter(
            est_public=True,
            statut='actif'
        )
        serializer = self.get_serializer(programmes, many=True)
        return Response(serializer.data)


# ========== EXERCICES ==========
class ExerciceViewSet(ModelViewSet):
    serializer_class = ExerciceSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Exercice.objects.all()  # ✅ AJOUTÉ
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['titre', 'description', 'instructions']
    ordering_fields = ['ordre_dans_programme', 'date_creation', 'nombre_realisations']
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()  # ✅ MODIFIÉ
        
        # Filtres selon le rôle
        if user.role == User.Role.THERAPEUTE:
            queryset = queryset.filter(
                Q(createur=user) | Q(est_public=True)
            )
        elif user.role == User.Role.PATIENT:
            queryset = queryset.filter(est_public=True, est_valide=True)
        elif user.role == User.Role.ADMIN:
            pass
        else:
            queryset = queryset.none()
        
        # Filtres par type
        type_exercice = self.request.query_params.get('type')
        if type_exercice:
            queryset = queryset.filter(type_exercice=type_exercice)
        
        programme_id = self.request.query_params.get('programme')
        if programme_id:
            queryset = queryset.filter(programme_id=programme_id)
        
        return queryset.select_related('createur', 'programme')
    
    def perform_create(self, serializer):
        serializer.save(createur=self.request.user)
    
    @action(detail=True, methods=['post'])
    def increment_vues(self, request, pk=None):
        exercice = self.get_object()
        exercice.increment_vues()
        return Response({'message': 'Vues incrémentées'})
    
    @action(detail=False, methods=['get'])
    def types_exercices(self, request):
        """Liste des types d'exercices disponibles"""
        types = Exercice.TypeExercice.choices
        return Response([{'value': t[0], 'label': t[1]} for t in types])


# ========== ATTRIBUTIONS ==========
class AttributionProgrammeViewSet(ModelViewSet):
    serializer_class = AttributionProgrammeSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = AttributionProgramme.objects.all()  # ✅ AJOUTÉ
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()  # ✅ MODIFIÉ
        
        if user.role == User.Role.THERAPEUTE:
            return queryset.filter(
                therapeute=user
            ).select_related('patient', 'programme', 'therapeute')
        elif user.role == User.Role.PATIENT:
            return queryset.filter(
                patient=user
            ).select_related('patient', 'programme', 'therapeute')
        elif user.role == User.Role.ADMIN:
            return queryset.select_related('patient', 'programme', 'therapeute')
        
        return queryset.none()
    
    def perform_create(self, serializer):
        if self.request.user.role == User.Role.THERAPEUTE:
            serializer.save(therapeute=self.request.user)
            programme = serializer.validated_data['programme']
            programme.increment_attributions()
        else:
            raise PermissionDenied("Seuls les thérapeutes peuvent attribuer des programmes")
    
    @action(detail=True, methods=['get'])
    def exercices(self, request, pk=None):
        """Liste des exercices du programme attribué"""
        attribution = self.get_object()
        exercices = attribution.programme.exercices.all()
        serializer = ExerciceSerializer(exercices, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def realisations(self, request, pk=None):
        """Liste des réalisations pour cette attribution"""
        attribution = self.get_object()
        realisations = attribution.realisations.all()
        serializer = RealisationExerciceSerializer(realisations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def terminer(self, request, pk=None):
        """Marquer l'attribution comme terminée"""
        attribution = self.get_object()
        attribution.statut = 'termine'
        attribution.date_fin_reelle = timezone.now()
        attribution.save()
        return Response({'message': 'Programme terminé avec succès'})


# ========== RÉALISATIONS ==========
class RealisationExerciceViewSet(ModelViewSet):
    serializer_class = RealisationExerciceSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = RealisationExercice.objects.all()  # ✅ AJOUTÉ
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()  # ✅ MODIFIÉ
        
        if user.role == User.Role.PATIENT:
            return queryset.filter(patient=user)
        elif user.role == User.Role.THERAPEUTE:
            patient_ids = user.patients.values_list('patient_id', flat=True)
            return queryset.filter(patient_id__in=patient_ids)
        elif user.role == User.Role.ADMIN:
            return queryset
        
        return queryset.none()
    
    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.PATIENT:
            raise PermissionDenied("Seuls les patients peuvent enregistrer des réalisations")
        
        exercice = serializer.validated_data['exercice']
        attribution = serializer.validated_data['attribution']
        
        if attribution.patient != user:
            raise PermissionDenied("Vous ne pouvez pas enregistrer de réalisation pour cette attribution")
        
        if exercice.programme != attribution.programme:
            raise PermissionDenied("Cet exercice ne fait pas partie du programme attribué")
        
        serializer.save(patient=user)
    
    @action(detail=False, methods=['get'])
    def aujourdhui(self, request):
        """Réalisations d'aujourd'hui"""
        aujourdhui = timezone.now().date()
        realisations = self.get_queryset().filter(
            date_realisation__date=aujourdhui
        )
        serializer = self.get_serializer(realisations, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistiques(self, request):
        """Statistiques des réalisations"""
        queryset = self.get_queryset()
        
        total = queryset.count()
        completes = queryset.filter(est_complete=True).count()
        
        stats = queryset.filter(
            niveau_difficulte__isnull=False,
            niveau_douleur__isnull=False
        ).aggregate(
            difficulte_moyenne=Avg('niveau_difficulte'),
            douleur_moyenne=Avg('niveau_douleur'),
            duree_totale=Sum('duree_minutes')
        )
        
        return Response({
            'total_realisations': total,
            'realisations_completes': completes,
            'taux_completion': (completes / total * 100) if total > 0 else 0,
            **stats
        })




# ========== STATISTIQUES ==========
class StatistiquesView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.role == User.Role.THERAPEUTE:
            return self.get_stats_therapeute(user)
        elif user.role == User.Role.PATIENT:
            return self.get_stats_patient(user)
        elif user.role == User.Role.ADMIN:
            return self.get_stats_admin()
        
        return Response({})
    
    def get_stats_therapeute(self, user):
        # Patients actifs
        patients_actifs = user.patients.filter(est_actif=True).count()
        
        # Programmes attribués
        attributions = AttributionProgramme.objects.filter(therapeute=user)
        programmes_actifs = attributions.filter(statut='en_cours').count()
        programmes_termines = attributions.filter(statut='termine').count()
        
        # Progression moyenne
        progression_moyenne = attributions.filter(statut='en_cours').aggregate(
            avg=Avg('progression')
        )['avg'] or 0
        
        # Réalisations récentes (7 derniers jours)
        date_limit = timezone.now() - timedelta(days=7)
        realisations_recentes = RealisationExercice.objects.filter(
            attribution__therapeute=user,
            date_realisation__gte=date_limit
        ).count()
        
        return Response({
            'patients_actifs': patients_actifs,
            'programmes_actifs': programmes_actifs,
            'programmes_termines': programmes_termines,
            'progression_moyenne': round(progression_moyenne, 2),
            'realisations_7_jours': realisations_recentes,
        })
    
    def get_stats_patient(self, user):
        # Programmes actifs
        attributions = AttributionProgramme.objects.filter(patient=user)
        programmes_actifs = attributions.filter(statut='en_cours').count()
        programmes_termines = attributions.filter(statut='termine').count()
        
        # Progression actuelle
        progression_actuelle = attributions.filter(statut='en_cours').aggregate(
            avg=Avg('progression')
        )['avg'] or 0
        
        # Exercices aujourd'hui
        aujourdhui = timezone.now().date()
        exercices_aujourdhui = RealisationExercice.objects.filter(
            patient=user,
            date_realisation__date=aujourdhui
        ).count()
        
        # Série actuelle (jours consécutifs)
        serie = self.calculer_serie(user)
        
        # Réalisations totales
        realisations_total = RealisationExercice.objects.filter(patient=user).count()
        realisations_completes = RealisationExercice.objects.filter(
            patient=user,
            est_complete=True
        ).count()
        
        return Response({
            'programmes_actifs': programmes_actifs,
            'programmes_termines': programmes_termines,
            'progression_actuelle': round(progression_actuelle, 2),
            'exercices_aujourdhui': exercices_aujourdhui,
            'serie_jours': serie,
            'realisations_total': realisations_total,
            'realisations_completes': realisations_completes,
            'taux_completion': (realisations_completes / realisations_total * 100) if realisations_total > 0 else 0,
        })
    
    def get_stats_admin(self):
        # Statistiques globales
        total_programmes = ProgrammeReeducation.objects.count()
        total_exercices = Exercice.objects.count()
        total_attributions = AttributionProgramme.objects.count()
        total_realisations = RealisationExercice.objects.count()
        
        # Programmes les plus populaires
        programmes_populaires = ProgrammeReeducation.objects.annotate(
            nb_attributions=Count('attributions')
        ).order_by('-nb_attributions')[:5]
        
        # Exercices les plus réalisés
        exercices_populaires = Exercice.objects.annotate(
            nb_realisations=Count('realisations')
        ).order_by('-nb_realisations')[:5]
        
        return Response({
            'total_programmes': total_programmes,
            'total_exercices': total_exercices,
            'total_attributions': total_attributions,
            'total_realisations': total_realisations,
            'programmes_populaires': ProgrammeReeducationSerializer(
                programmes_populaires, many=True
            ).data,
            'exercices_populaires': ExerciceSerializer(
                exercices_populaires, many=True
            ).data,
        })
    
    def calculer_serie(self, user):
        """Calcule le nombre de jours consécutifs avec au moins un exercice"""
        aujourdhui = timezone.now().date()
        serie = 0
        
        for i in range(30):  # Vérifier sur 30 jours max
            date_check = aujourdhui - timedelta(days=i)
            has_exercice = RealisationExercice.objects.filter(
                patient=user,
                date_realisation__date=date_check,
                est_complete=True
            ).exists()
            
            if has_exercice:
                serie += 1
            else:
                break
        
        return serie


class ProgressionPatientView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, patient_id=None):
        user = request.user
        
        # Vérifier les permissions
        if user.role == User.Role.THERAPEUTE:
            # Vérifier que c'est un patient du thérapeute
            if not user.patients.filter(patient_id=patient_id).exists():
                return Response(
                    {'error': 'Patient non trouvé'},
                    status=status.HTTP_404_NOT_FOUND
                )
            patient = get_object_or_404(User, id=patient_id)
        elif user.role == User.Role.PATIENT:
            patient = user
        else:
            return Response(
                {'error': 'Accès non autorisé'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Calculer la progression sur 30 jours
        date_debut = timezone.now() - timedelta(days=30)
        
        # Récupérer les données jour par jour
        progression_data = []
        
        for i in range(30):
            date_courante = date_debut + timedelta(days=i)
            
            # Réalisations ce jour-là
            realisations = RealisationExercice.objects.filter(
                patient=patient,
                date_realisation__date=date_courante,
                est_complete=True
            )
            
            # Calculer la progression
            total_exercices = realisations.count()
            if total_exercices > 0:
                progression = (realisations.filter(est_complete=True).count() / total_exercices) * 100
            else:
                progression = 0
            
            # Durée totale
            duree_totale = realisations.aggregate(
                total=Sum('duree_minutes')
            )['total'] or 0
            
            progression_data.append({
                'date': date_courante.date(),
                'progression': round(progression, 2),
                'exercices_completes': realisations.filter(est_complete=True).count(),
                'duree_totale': duree_totale,
            })
        
        serializer = PatientProgressionSerializer(progression_data, many=True)
        return Response(serializer.data)