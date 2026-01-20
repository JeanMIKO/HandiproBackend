from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from django.db.models import Q, Count, Avg, F
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework import serializers
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from .models import PointEntreprise, OffreEmploi, AmenagementPoste, Candidature
from .serializers import (
    PointEntrepriseSerializer, OffreEmploiSerializer,
    AmenagementPosteSerializer, CandidatureSerializer,
    OffreStatsSerializer, EntrepriseStatsSerializer
)
from users.models import User


# ========== ENTREPRISES ==========
class PointEntrepriseViewSet(ModelViewSet):
    serializer_class = PointEntrepriseSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = PointEntreprise.objects.all()  
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom_entreprise', 'secteur_activite', 'localisation_siege']
    ordering_fields = ['score_inclusivite', 'date_creation']
    
    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset() 
        queryset = PointEntreprise.objects.all()
        
        # Filtres selon le rôle
        if user.role == User.Role.ENTREPRISE:
            # Les entreprises voient seulement leur profil
            queryset = queryset.filter(utilisateur=user)
        elif user.role == User.Role.ADMIN:
            # Admins voient tout
            pass
        else:
            # Patients et thérapeutes voient les entreprises validées
            queryset = queryset.filter(est_valide=True)
        
        # Filtres supplémentaires
        secteur = self.request.query_params.get('secteur')
        if secteur:
            queryset = queryset.filter(secteur_activite=secteur)
        
        score_min = self.request.query_params.get('score_min')
        if score_min:
            queryset = queryset.filter(score_inclusivite__gte=score_min)
        
        return queryset.select_related('utilisateur')
    
    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.ENTREPRISE:
            raise PermissionDenied("Seuls les entreprises peuvent créer un profil entreprise")
        
        # Vérifier qu'il n'a pas déjà un profil entreprise
        if hasattr(user, 'entreprise'):
            raise serializers.ValidationError("Vous avez déjà un profil entreprise")
        
        serializer.save(utilisateur=user)
    
    @action(detail=True, methods=['post'])
    def valider(self, request, pk=None):
        """Valider une entreprise (admin seulement)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Action réservée aux administrateurs'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        entreprise = self.get_object()
        entreprise.est_valide = True
        entreprise.date_validation = timezone.now()
        entreprise.save()
        
        return Response({'message': 'Entreprise validée avec succès'})
    
    @action(detail=True, methods=['get'])
    def offres(self, request, pk=None):
        """Liste des offres de l'entreprise"""
        entreprise = self.get_object()
        offres = entreprise.offres.filter(est_active=True, est_valide=True)
        serializer = OffreEmploiSerializer(offres, many=True)
        return Response(serializer.data)


# ========== OFFRES D'EMPLOI ==========
class OffreEmploiViewSet(ModelViewSet):
    serializer_class = OffreEmploiSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = OffreEmploi.objects.all() 
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['titre_poste', 'description', 'localisation']
    ordering_fields = ['date_publication', 'salaire_estime', 'niveau_adaptation']
    
    def get_queryset(self):
        user = self.request.user
        queryset = OffreEmploi.objects.all()
        
        # Filtres selon le rôle
        if user.role == User.Role.ENTREPRISE:
            # Entreprises voient leurs offres
            if hasattr(user, 'entreprise'):
                queryset = queryset.filter(entreprise=user.entreprise)
            else:
                queryset = queryset.none()
        elif user.role == User.Role.PATIENT:
            # Patients voient les offres actives et validées
            queryset = queryset.filter(
                est_active=True,
                est_valide=True,
                date_limite__gte=timezone.now()
            )
        elif user.role == User.Role.ADMIN:
            # Admins voient tout
            pass
        else:
            # Thérapeutes voient aussi les offres
            queryset = queryset.filter(
                est_active=True,
                est_valide=True,
                date_limite__gte=timezone.now()
            )
        
        # Filtres avancés
        type_contrat = self.request.query_params.get('type_contrat')
        if type_contrat:
            queryset = queryset.filter(type_contrat=type_contrat)
        
        niveau_adaptation = self.request.query_params.get('niveau_adaptation')
        if niveau_adaptation:
            queryset = queryset.filter(niveau_adaptation=niveau_adaptation)
        
        localisation = self.request.query_params.get('localisation')
        if localisation:
            queryset = queryset.filter(localisation__icontains=localisation)
        
        teletravail = self.request.query_params.get('teletravail')
        if teletravail and teletravail.lower() == 'true':
            queryset = queryset.filter(tele_travail_possible=True)
        
        # Filtre pour les compétences du patient
        if user.role == User.Role.PATIENT and self.request.query_params.get('match_competences'):
            try:
                profil_pro = user.profil_professionnel
                competences = set(profil_pro.competences or [])
                if competences:
                    # Filtre basique - dans une vraie app, on utiliserait PostgreSQL full-text search
                    queryset = queryset.filter(
                        Q(competences_requises__overlap=list(competences)) |
                        Q(competences_souhaitees__overlap=list(competences))
                    )
            except:
                pass
        
        return queryset.select_related('entreprise').prefetch_related('amenagements')
    
    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.ENTREPRISE:
            raise PermissionDenied("Seuls les entreprises peuvent créer des offres")
        
        if not hasattr(user, 'entreprise'):
            raise PermissionDenied("Vous devez d'abord créer un profil entreprise")
        
        if not user.entreprise.est_valide:
            raise PermissionDenied("Votre entreprise doit être validée pour publier des offres")
        
        serializer.save(entreprise=user.entreprise)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.increment_vues()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def valider(self, request, pk=None):
        """Valider une offre (admin seulement)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Action réservée aux administrateurs'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        offre = self.get_object()
        offre.est_valide = True
        offre.save()
        
        return Response({'message': 'Offre validée avec succès'})
    
    @action(detail=True, methods=['get'])
    def candidatures(self, request, pk=None):
        """Liste des candidatures pour cette offre"""
        offre = self.get_object()
        user = request.user
        
        # Vérifier les permissions
        if user.role != User.Role.ENTREPRISE or not hasattr(user, 'entreprise'):
            return Response(
                {'error': 'Accès non autorisé'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if offre.entreprise != user.entreprise:
            return Response(
                {'error': 'Cette offre ne vous appartient pas'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        candidatures = offre.candidatures.all()
        serializer = CandidatureSerializer(candidatures, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def filtres_disponibles(self, request):
        """Retourne les filtres disponibles pour les offres"""
        return Response({
            'types_contrat': [
                {'value': t[0], 'label': t[1]}
                for t in OffreEmploi.TypeContrat.choices
            ],
            'niveaux_adaptation': [
                {'value': n[0], 'label': n[1]}
                for n in OffreEmploi.NiveauAdaptation.choices
            ],
            'secteurs_activite': [
                {'value': s[0], 'label': s[1]}
                for s in PointEntreprise.SecteurActivite.choices
            ],
        })


# ========== AMÉNAGEMENTS ==========
class AmenagementPosteViewSet(ModelViewSet):
    serializer_class = AmenagementPosteSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = AmenagementPoste.objects.all()
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == User.Role.ENTREPRISE:
            # Entreprises voient les aménagements de leurs offres
            if hasattr(user, 'entreprise'):
                return AmenagementPoste.objects.filter(
                    offre__entreprise=user.entreprise
                )
        elif user.role == User.Role.ADMIN:
            return AmenagementPoste.objects.all()
        else:
            # Patients et thérapeutes voient les aménagements des offres publiques
            return AmenagementPoste.objects.filter(
                offre__est_active=True,
                offre__est_valide=True
            )
        
        return AmenagementPoste.objects.none()
    
    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.ENTREPRISE:
            raise PermissionDenied("Seuls les entreprises peuvent créer des aménagements")
        
        offre = serializer.validated_data['offre']
        if offre.entreprise != user.entreprise:
            raise PermissionDenied("Cette offre ne vous appartient pas")
        
        serializer.save()
    
    @action(detail=False, methods=['get'])
    def categories_disponibles(self, request):
        """Liste des catégories d'aménagement disponibles"""
        categories = AmenagementPoste.CategorieAmenagement.choices
        return Response([{'value': c[0], 'label': c[1]} for c in categories])


# ========== CANDIDATURES ==========
class CandidatureViewSet(ModelViewSet):
    serializer_class = CandidatureSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Candidature.objects.all() 
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == User.Role.PATIENT:
            return Candidature.objects.filter(professionnel=user)
        elif user.role == User.Role.ENTREPRISE:
            if hasattr(user, 'entreprise'):
                return Candidature.objects.filter(
                    offre__entreprise=user.entreprise
                )
        elif user.role == User.Role.ADMIN:
            return Candidature.objects.all()
        
        return Candidature.objects.none()
    
    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.PATIENT:
            raise PermissionDenied("Seuls les patients peuvent postuler")
        
        offre = serializer.validated_data['offre']
        
        # Vérifications
        if not offre.est_active or not offre.est_valide:
            raise PermissionDenied("Cette offre n'est plus disponible")
        
        if offre.est_expiree():
            raise PermissionDenied("La date limite de candidature est dépassée")
        
        # Vérifier le profil professionnel
        if not hasattr(user, 'profil_professionnel'):
            raise PermissionDenied("Vous devez compléter votre profil professionnel avant de postuler")
        
        serializer.save(professionnel=user)
    
    @action(detail=True, methods=['post'])
    def changer_statut(self, request, pk=None):
        """Changer le statut d'une candidature (entreprise seulement)"""
        candidature = self.get_object()
        user = request.user
        
        # Vérifier les permissions
        if user.role != User.Role.ENTREPRISE or not hasattr(user, 'entreprise'):
            return Response(
                {'error': 'Action réservée aux entreprises'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if candidature.offre.entreprise != user.entreprise:
            return Response(
                {'error': 'Cette candidature ne concerne pas votre entreprise'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        nouveau_statut = request.data.get('statut')
        feedback = request.data.get('feedback', '')
        
        if nouveau_statut not in dict(Candidature.StatutCandidature.choices):
            return Response(
                {'error': 'Statut invalide'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        candidature.statut = nouveau_statut
        candidature.feedback_recruteur = feedback
        candidature.date_feedback = timezone.now()
        
        # Mettre à jour la date selon le statut
        if nouveau_statut == 'examinee':
            candidature.date_examen = timezone.now()
        elif nouveau_statut == 'entretien':
            candidature.date_entretien = timezone.now()
        elif nouveau_statut in ['acceptee', 'refusee']:
            candidature.date_decision = timezone.now()
        
        candidature.save()
        
        return Response({'message': 'Statut mis à jour avec succès'})


# ========== STATISTIQUES ==========
class EmploiStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.role == User.Role.ENTREPRISE:
            return self.get_stats_entreprise(user)
        elif user.role == User.Role.PATIENT:
            return self.get_stats_patient(user)
        elif user.role == User.Role.ADMIN:
            return self.get_stats_admin()
        
        return Response({})
    
    def get_stats_entreprise(self, user):
        try:
            entreprise = user.entreprise
            
            # Offres
            offres_total = entreprise.offres.count()
            offres_actives = entreprise.offres.filter(est_active=True).count()
            offres_validees = entreprise.offres.filter(est_valide=True).count()
            
            # Candidatures
            candidatures_total = Candidature.objects.filter(
                offre__entreprise=entreprise
            ).count()
            
            candidatures_par_statut = Candidature.objects.filter(
                offre__entreprise=entreprise
            ).values('statut').annotate(count=Count('id'))
            
            # Score de matching moyen
            score_moyen = Candidature.objects.filter(
                offre__entreprise=entreprise,
                score_matching__isnull=False
            ).aggregate(avg=Avg('score_matching'))['avg'] or 0
            
            return Response({
                'offres_total': offres_total,
                'offres_actives': offres_actives,
                'offres_validees': offres_validees,
                'candidatures_total': candidatures_total,
                'candidatures_par_statut': dict(
                    (item['statut'], item['count'])
                    for item in candidatures_par_statut
                ),
                'score_matching_moyen': round(score_moyen, 2),
                'score_inclusivite': entreprise.score_inclusivite,
                'nb_embauches_ph': entreprise.nb_embauches_ph,
            })
        except:
            return Response({
                'error': 'Profil entreprise non trouvé'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def get_stats_patient(self, user):
        # Candidatures
        candidatures_total = user.candidatures.count()
        
        candidatures_par_statut = user.candidatures.values('statut').annotate(
            count=Count('id')
        )
        
        # Score de matching moyen
        score_moyen = user.candidatures.filter(
            score_matching__isnull=False
        ).aggregate(avg=Avg('score_matching'))['avg'] or 0
        
        # Offres consultées récemment
        offres_consultees = OffreEmploi.objects.filter(
            nombre_vues__gt=0
        ).order_by('-date_publication')[:5]
        
        offres_data = OffreEmploiSerializer(offres_consultees, many=True).data
        
        return Response({
            'candidatures_total': candidatures_total,
            'candidatures_par_statut': dict(
                (item['statut'], item['count'])
                for item in candidatures_par_statut
            ),
            'score_matching_moyen': round(score_moyen, 2),
            'offres_recentes': offres_data,
        })
    
    def get_stats_admin(self):
        # Statistiques globales
        entreprises_total = PointEntreprise.objects.count()
        entreprises_validees = PointEntreprise.objects.filter(est_valide=True).count()
        
        offres_total = OffreEmploi.objects.count()
        offres_actives = OffreEmploi.objects.filter(est_active=True).count()
        offres_validees = OffreEmploi.objects.filter(est_valide=True).count()
        
        candidatures_total = Candidature.objects.count()
        
        # Entreprises les plus inclusives
        entreprises_inclusives = PointEntreprise.objects.order_by(
            '-score_inclusivite'
        )[:5]
        
        # Offres les plus populaires
        offres_populaires = OffreEmploi.objects.order_by(
            '-nombre_candidatures'
        )[:5]
        
        return Response({
            'entreprises_total': entreprises_total,
            'entreprises_validees': entreprises_validees,
            'offres_total': offres_total,
            'offres_actives': offres_actives,
            'offres_validees': offres_validees,
            'candidatures_total': candidatures_total,
            'entreprises_inclusives': PointEntrepriseSerializer(
                entreprises_inclusives, many=True
            ).data,
            'offres_populaires': OffreEmploiSerializer(
                offres_populaires, many=True
            ).data,
        })


# ========== RECHERCHE AVANCÉE ==========
class RechercheOffresView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.role not in [User.Role.PATIENT, User.Role.ADMIN]:
            return Response(
                {'error': 'Accès non autorisé'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Récupérer les paramètres de recherche
        search = request.query_params.get('search', '')
        localisation = request.query_params.get('localisation', '')
        type_contrat = request.query_params.get('type_contrat', '')
        niveau_adaptation = request.query_params.get('niveau_adaptation', '')
        teletravail = request.query_params.get('teletravail')
        secteur = request.query_params.get('secteur', '')
        
        # Construction de la requête
        queryset = OffreEmploi.objects.filter(
            est_active=True,
            est_valide=True,
            date_limite__gte=timezone.now()
        )
        
        if search:
            queryset = queryset.filter(
                Q(titre_poste__icontains=search) |
                Q(description__icontains=search) |
                Q(responsabilites__icontains=search)
            )
        
        if localisation:
            queryset = queryset.filter(localisation__icontains=localisation)
        
        if type_contrat:
            queryset = queryset.filter(type_contrat=type_contrat)
        
        if niveau_adaptation:
            queryset = queryset.filter(niveau_adaptation=niveau_adaptation)
        
        if teletravail and teletravail.lower() == 'true':
            queryset = queryset.filter(tele_travail_possible=True)
        
        if secteur:
            queryset = queryset.filter(entreprise__secteur_activite=secteur)
        
        # Tri par défaut : date de publication décroissante
        queryset = queryset.order_by('-date_publication')
        
        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        start = (page - 1) * page_size
        end = start + page_size
        
        offres_page = queryset[start:end]
        total = queryset.count()
        
        serializer = OffreEmploiSerializer(offres_page, many=True)
        
        return Response({
            'offres': serializer.data,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
        })