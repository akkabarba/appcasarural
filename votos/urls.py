from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("hoy/", views.hoy, name="hoy"),
    path("enviar/", views.enviar_votacion, name="enviar_votacion"),
    path("admin/", views.admin_panel, name="admin_panel"),
    path("admin/reset/<int:voter_id>/", views.reset_votante, name="reset_votante"),
    path("revelar/", views.revelar, name="revelar"),
    path("historico/", views.historico, name="historico"),
]
