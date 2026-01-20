from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet, PreferenceNotificationView,
    NotificationRappelView
)

router = DefaultRouter()
router.register(r'notifications', NotificationViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('preferences/', PreferenceNotificationView.as_view(), name='preferences_notifications'),
    path('rappels/', NotificationRappelView.as_view(), name='creer_rappel'),
]