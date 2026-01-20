from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from .models import User, ProfilHandicap, ProfilTherapeute, ProfilProfessionnel, PatientTherapeute
from .serializers import (
    UserSerializer, RegisterSerializer, LoginSerializer,
    ProfilHandicapSerializer, ProfilTherapeuteSerializer,
    ProfilProfessionnelSerializer, PatientTherapeuteSerializer,
    ChangePasswordSerializer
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