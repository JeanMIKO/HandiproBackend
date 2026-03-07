from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView, LoginView, LogoutView,
    UserProfileView, ProfilHandicapView,
    ProfilTherapeuteView, ProfilProfessionnelView,
    ChangePasswordView, UserStatsView,
    PatientTherapeuteListView, PatientTherapeuteDetailView,UserListView, UserDetailView, 
    UpdateUserStatusView, ValidateUserView
)
from rest_framework.routers import DefaultRouter
from .views import UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    # Authentification
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Profil utilisateur
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('change-password/', ChangePasswordView.as_view(), name='change_password'),
    
    # Profils spécifiques
    path('profil-handicap/', ProfilHandicapView.as_view(), name='profil_handicap'),
    path('profil-therapeute/', ProfilTherapeuteView.as_view(), name='profil_therapeute'),
    path('profil-professionnel/', ProfilProfessionnelView.as_view(), name='profil_professionnel'),
    
    # Statistiques
    path('stats/', UserStatsView.as_view(), name='user_stats'),
    
    # Relations patient-thérapeute
    path('patient-therapeute/', PatientTherapeuteListView.as_view(), name='patient_therapeute_list'),
    path('patient-therapeute/<uuid:pk>/', PatientTherapeuteDetailView.as_view(), name='patient_therapeute_detail'),

    path('admin/users/', UserListView.as_view(), name='admin_user_list'),
    path('admin/users/<uuid:user_id>/', UserDetailView.as_view(), name='admin_user_detail'),
    path('admin/users/<uuid:user_id>/status/', UpdateUserStatusView.as_view(), name='update_user_status'),
    path('admin/users/<uuid:user_id>/validate/', ValidateUserView.as_view(), name='validate_user'),
    ]

urlpatterns += router.urls