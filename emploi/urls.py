from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PointEntrepriseViewSet, OffreEmploiViewSet,
    AmenagementPosteViewSet, CandidatureViewSet,
    EmploiStatsView, RechercheOffresView
)

router = DefaultRouter()
router.register(r'entreprises', PointEntrepriseViewSet)
router.register(r'offres', OffreEmploiViewSet)
router.register(r'amenagements', AmenagementPosteViewSet)
router.register(r'candidatures', CandidatureViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('stats/', EmploiStatsView.as_view(), name='emploi_stats'),
    path('recherche/', RechercheOffresView.as_view(), name='recherche_offres'),
]