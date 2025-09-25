from django.urls import path
from django.contrib.auth import views as auth_views 
from . import views

urlpatterns = [
    path('', views.calendario, name='calendario'),
    path('reserva/', views.fazer_reserva, name='fazer_reserva'),
    path('reserva/<str:data>/', views.fazer_reserva, name='fazer_reserva_com_data'),
    path('confirmacao/', views.confirmacao, name='confirmacao'),
    path('editar/<int:reserva_id>/', views.editar_reserva, name='editar_reserva'),
    path('lista/', views.lista_reservas, name='lista_reservas'),
    path('excluir/<int:reserva_id>/', views.excluir_reserva, name='excluir_reserva'),
    path('pagamentos/', views.gerenciar_pagamentos, name='gerenciar_pagamentos'),
    path('faturamento/', views.relatorio_faturamento, name='relatorio_faturamento'), 
    path('pagamentos/marcar_pago/<int:reserva_id>/', views.marcar_como_pago, name='marcar_como_pago'),
    path('reservas/<int:reserva_id>/visualizar/', views.visualizar_reserva, name='visualizar_reserva'),
    path('reserva/<int:reserva_id>/pagar_restante/', views.pagar_restante_reserva, name='pagar_restante_reserva'),

    path('login/', auth_views.LoginView.as_view(template_name='reservas/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]