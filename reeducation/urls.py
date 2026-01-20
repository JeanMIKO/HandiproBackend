from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProgrammeReeducationViewSet, ExerciceViewSet,
    AttributionProgrammeViewSet, RealisationExerciceViewSet,
    StatistiquesView, ProgressionPatientView
)

router = DefaultRouter()
router.register(r'programmes', ProgrammeReeducationViewSet, basename='programme')
router.register(r'exercices', ExerciceViewSet, basename='exercice')
router.register(r'attributions', AttributionProgrammeViewSet, basename='attribution')
router.register(r'realisations', RealisationExerciceViewSet, basename='realisation')

urlpatterns = [
    path('', include(router.urls)),
    path('statistiques/', StatistiquesView.as_view(), name='statistiques'),
    path('progression/<uuid:patient_id>/', ProgressionPatientView.as_view(), name='progression_patient'),
    path('progression/', ProgressionPatientView.as_view(), name='progression_self'),
]