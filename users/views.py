from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework.permissions import IsAdminUser
from .models import User, ProfilHandicap, ProfilTherapeute, ProfilProfessionnel, PatientTherapeute
from .serializers import (
    UserSerializer, RegisterSerializer, LoginSerializer,
    ProfilHandicapSerializer, ProfilTherapeuteSerializer,
    ProfilProfessionnelSerializer, PatientTherapeuteSerializer,
    ChangePasswordSerializer
)

from rest_framework import viewsets
from django.db.models import Q

from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

class UserListView(generics.ListAPIView):
    """Vue pour lister les utilisateurs (admin uniquement)"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def get_queryset(self):
        queryset = User.objects.all()
        
        # Filtre par recherche
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(email__icontains=search) |
                Q(username__icontains=search) |
                Q(prenom__icontains=search) |
                Q(nom__icontains=search)
            )
        
        # Filtre par rôle
        role = self.request.query_params.get('role', None)
        if role:
            queryset = queryset.filter(role=role)
        
        # Filtre par statut actif
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            is_active_bool = is_active.lower() == 'true'
            queryset = queryset.filter(est_actif=is_active_bool)
        
        # Filtre par statut de validation
        est_valide = self.request.query_params.get('est_valide', None)
        if est_valide is not None:
            est_valide_bool = est_valide.lower() == 'true'
            queryset = queryset.filter(est_valide=est_valide_bool)
        
        return queryset.order_by('-date_inscription')


class UserDetailView(generics.RetrieveUpdateAPIView):
    """Vue pour gérer un utilisateur spécifique (admin uniquement)"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    queryset = User.objects.all()
    lookup_field = 'id'


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ['role', 'est_valide', 'est_actif']
    search_fields = ['email', 'username', 'prenom', 'nom']


class UpdateUserStatusView(APIView):
    """Vue pour mettre à jour le statut d'un utilisateur"""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def patch(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
            is_active = request.data.get('is_active')
            
            if is_active is not None:
                user.est_actif = is_active
                user.save()
                return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Le champ is_active est requis'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except User.DoesNotExist:
            return Response(
                {'error': 'Utilisateur non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )


class ValidateUserView(APIView):
    """Vue pour valider un utilisateur"""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def patch(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
            est_valide = request.data.get('est_valide')
            
            if est_valide is not None:
                user.est_valide = est_valide
                if est_valide:
                    user.date_validation = timezone.now()
                user.save()
                return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Le champ est_valide est requis'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except User.DoesNotExist:
            return Response(
                {'error': 'Utilisateur non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Création automatique du profil selon le rôle
        if user.role == User.Role.PATIENT:
            ProfilHandicap.objects.create(utilisateur=user)
            ProfilProfessionnel.objects.create(utilisateur=user)
        elif user.role == User.Role.THERAPEUTE:
            ProfilTherapeute.objects.create(utilisateur=user)
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Compte créé avec succès'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Déconnexion réussie"}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(serializer.data)


class ProfilHandicapView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfilHandicapSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        user = self.request.user
        if user.role != User.Role.PATIENT:
            raise PermissionDenied("Accès réservé aux patients")
        return get_object_or_404(ProfilHandicap, utilisateur=user)


class ProfilTherapeuteView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfilTherapeuteSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        user = self.request.user
        if user.role != User.Role.THERAPEUTE:
            raise PermissionDenied("Accès réservé aux thérapeutes")
        return get_object_or_404(ProfilTherapeute, utilisateur=user)


class ProfilProfessionnelView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfilProfessionnelSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        user = self.request.user
        if user.role != User.Role.PATIENT:
            raise PermissionDenied("Accès réservé aux patients")
        return get_object_or_404(ProfilProfessionnel, utilisateur=user)


class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Invalider tous les tokens existants
        RefreshToken.for_user(user)
        
        return Response({"message": "Mot de passe changé avec succès"}, status=status.HTTP_200_OK)


class UserStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.role == User.Role.ADMIN:
            total_users = User.objects.count()
            total_patients = User.objects.filter(role=User.Role.PATIENT).count()
            total_therapeutes = User.objects.filter(role=User.Role.THERAPEUTE).count()
            total_entreprises = User.objects.filter(role=User.Role.ENTREPRISE).count()
            
            return Response({
                'total_users': total_users,
                'total_patients': total_patients,
                'total_therapeutes': total_therapeutes,
                'total_entreprises': total_entreprises,
            })
        
        elif user.role == User.Role.THERAPEUTE:
            patients_count = PatientTherapeute.objects.filter(
                therapeute=user, est_actif=True
            ).count()
            
            return Response({
                'patients_count': patients_count,
            })
        
        return Response({})


# Gestion des relations patient-thérapeute
class PatientTherapeuteListView(generics.ListCreateAPIView):
    serializer_class = PatientTherapeuteSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.THERAPEUTE:
            return PatientTherapeute.objects.filter(therapeute=user, est_actif=True)
        elif user.role == User.Role.PATIENT:
            return PatientTherapeute.objects.filter(patient=user, est_actif=True)
        return PatientTherapeute.objects.none()
    
    def perform_create(self, serializer):
        if self.request.user.role == User.Role.THERAPEUTE:
            serializer.save(therapeute=self.request.user)
        elif self.request.user.role == User.Role.PATIENT:
            serializer.save(patient=self.request.user)


class PatientTherapeuteDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PatientTherapeuteSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.THERAPEUTE:
            return PatientTherapeute.objects.filter(therapeute=user)
        elif user.role == User.Role.PATIENT:
            return PatientTherapeute.objects.filter(patient=user)
        return PatientTherapeute.objects.none()