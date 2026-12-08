from django.urls import path

from . import views


urlpatterns = [
    path("health/", views.health, name="health"),
    path("challenges/", views.challenges, name="challenges"),
    path("analyze/", views.analyze, name="analyze"),
]
