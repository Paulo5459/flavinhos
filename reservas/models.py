from django.db import models
from django.utils import timezone
import re 

class Cliente(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return self.nome

    # Método para obter o número formatado para WhatsApp (55DDDNÚMERO)
    def get_whatsapp_number_formatted(self):
        if not self.telefone:
            return None
        
        
        numero_limpo = re.sub(r'\D', '', self.telefone)
        
        if numero_limpo.startswith('55'):
            return numero_limpo
       
        elif numero_limpo.startswith('0') and len(numero_limpo) >= 11: 
            return f'55{numero_limpo[1:]}'
      
        elif len(numero_limpo) == 10 or len(numero_limpo) == 11: 
            return f'55{numero_limpo}'
        
        return numero_limpo

class Reserva(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, null=True)
    data_evento = models.DateField()
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField()
    valor_total = models.DecimalField(max_digits=10, decimal_places=2)
    sinal_pago = models.DecimalField(max_digits=10, decimal_places=2)
    data_reserva = models.DateTimeField(default=timezone.now)
    pago_integral = models.BooleanField(default=False)
    observacoes = models.TextField(blank=True, null=True)
    data_solicitacao = models.DateTimeField(auto_now_add=True, verbose_name="Data da Solicitação")

    def __str__(self):
        return f"Reserva de {self.cliente.nome} em {self.data_evento}"
    
    class Meta:
        ordering = ['data_evento']