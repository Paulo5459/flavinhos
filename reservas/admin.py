from django.contrib import admin
from .models import Cliente, Reserva

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'email', 'telefone')
    search_fields = ('nome', 'email', 'telefone')

@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ('cliente', 'data_evento', 'horario_inicio', 'valor_total', 'sinal_pago')
    list_filter = ('data_evento',)
    date_hierarchy = 'data_evento'
    search_fields = ('cliente__nome', 'data_evento')