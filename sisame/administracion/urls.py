from django.urls import path
from . import views

app_name = "administracion"

urlpatterns = [
    path('usuarios/', views.usuarios_list, name='usuarios_list'),
    path('usuarios/crear/', views.usuarios_create, name='usuarios_create'),
    path('usuarios/editar/<int:pk>/', views.usuarios_update, name='usuarios_update'),
    path('usuarios/eliminar/<int:pk>/', views.usuarios_delete, name='usuarios_delete'),
]
