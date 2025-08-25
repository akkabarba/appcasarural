from django.contrib import admin
from django.urls import path, include
from votos import views as votos_views

urlpatterns = [
    path("djadmin/", admin.site.urls),
    path("admin/", votos_views.admin_panel, name="admin_panel"),
    path("", include("votos.urls")),
]
