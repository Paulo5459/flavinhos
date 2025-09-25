from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q, Sum, F, Case, When, Value, DecimalField
from django.contrib import messages
from .models import Reserva, Cliente 
from .forms import ReservaForm, ClienteForm
import json
from datetime import time, timedelta
from django.utils import timezone
from django.db.models.functions import ExtractMonth, ExtractYear 
from django.contrib.auth.decorators import login_required
import requests # Importe a biblioteca requests
import os 

# --- Função para enviar a mensagem via Evolution API ---
def enviar_confirmacao_whatsapp_evolution(reserva):
   
    server_url = os.getenv("EVOLUTION_API_URL", "http://localhost:8080") 
    api_key = os.getenv("EVOLUTION_API_KEY", "sua_chave_da_api_evolution") # Substitua pela sua chave REAL
    instance_name = os.getenv("EVOLUTION_API_INSTANCE", "sua_instancia_evolution") # Substitua pelo nome da sua instância REAL

    endpoint = f"{server_url}/message/sendText/{instance_name}"
    
    
    numero_whatsapp_cliente = reserva.cliente.get_whatsapp_number_formatted()

    if not numero_whatsapp_cliente:
        print(f"Erro: Número de WhatsApp para o cliente {reserva.cliente.nome} não formatado ou ausente.")
        return False 


    data_evento_formatada = reserva.data_evento.strftime("%d/%m/%Y")
    horario_evento = f"{reserva.horario_inicio.strftime('%H:%M')} às {reserva.horario_fim.strftime('%H:%M')}"
    
    valor_total_formatado = f"R$ {reserva.valor_total:.2f}".replace('.', ',')
    sinal_pago_formatado = f"R$ {reserva.sinal_pago:.2f}".replace('.', ',')
    
    valor_pendente = reserva.valor_total - reserva.sinal_pago
    valor_pendente_formatado = f"R$ {valor_pendente:.2f}".replace('.', ',')

    # Monta o corpo da mensagem
    body_message = (
        f"🎉 Olá, *{reserva.cliente.nome}*!\n\n"
        f"Sua reserva para *Flavinho's Festas* foi confirmada com sucesso!\n\n"
        f"--- *Detalhes da Sua Reserva:* ---\n"
        f"🗓️ *Data do Evento:* {data_evento_formatada}\n"
        f"⏰ *Horário:* {horario_evento}\n"
        f"💰 *Valor Total:* {valor_total_formatado}\n"
        f"💸 *Sinal Pago:* {sinal_pago_formatado}\n"
        f"Saldo Pendente: *{valor_pendente_formatado}*\n"
        f"---------------------------------\n\n"
        f"Aguardamos você para um evento incrível!\n"
        f"Qualquer dúvida, fale conosco. Obrigado!"
    )

    # Payload da requisição HTTP para a Evolution API
    payload = {
        "number": numero_whatsapp_cliente, # Número formatado
        "textMessage": {
            "text": body_message
        },
        "options": {
            "delay": 1200 # Um pequeno atraso para simular digitação humana
        }
    }
    
    # Headers da requisição (inclui a API Key)
    headers = {
        "Content-Type": "application/json",
        "apikey": api_key
    }

    try:
        # Envia a requisição POST
        response = requests.post(endpoint, json=payload, headers=headers)
        response.raise_for_status() # Lança exceção para status de erro (4xx ou 5xx)
        print("Mensagem de confirmação WhatsApp enviada com sucesso!")
        return True # Indica sucesso
        
    except requests.exceptions.RequestException as e:
        print(f"Erro ao enviar mensagem WhatsApp via Evolution API: {e}")
        # Opcional: registrar o erro em um log para debug
        return False # Indica falha no envio

# --- Suas Views Existentes ---

@login_required
def calendario(request):
    """
    Exibe o calendário com todas as reservas.
    """
    reservas = Reserva.objects.all()
    eventos = []
    for reserva in reservas:
        eventos.append({
            'title': 'Reservado',
            'start': f"{reserva.data_evento}T{reserva.horario_inicio}",
            'end': f"{reserva.data_evento}T{reserva.horario_fim}",
            'color': '#ff4c4c',
        })
    eventos_json = json.dumps(eventos)
    contexto = {
        'eventos': eventos_json
    }
    return render(request, 'reservas/calendario.html', contexto)

@login_required
def fazer_reserva(request, data=None):
    """
    Função para criar uma nova reserva.
    """
    if request.method == 'POST':
        form_cliente = ClienteForm(request.POST)
        form_reserva = ReservaForm(request.POST)

        if form_cliente.is_valid() and form_reserva.is_valid():
            data_evento = form_reserva.cleaned_data['data_evento']
            horario_inicio = form_reserva.cleaned_data['horario_inicio']
            horario_fim = form_reserva.cleaned_data['horario_fim']

            # Verifica sobreposição de horários
            reserva_existente = Reserva.objects.filter(data_evento=data_evento).filter(
                Q(horario_inicio__lt=horario_fim, horario_fim__gt=horario_inicio)
            ).exists()

            if reserva_existente:
                messages.error(request, 'O horário escolhido já está reservado. Por favor, escolha outro período.')
                return render(request, 'reservas/fazer_reserva.html', {
                    'form_cliente': form_cliente,
                    'form_reserva': form_reserva
                })

            # Tenta encontrar cliente existente ou criar um novo
            email = form_cliente.cleaned_data['email']
            cliente, created = Cliente.objects.get_or_create(
                email=email, 
                defaults={
                    'nome': form_cliente.cleaned_data['nome'],
                    'telefone': form_cliente.cleaned_data['telefone']
                }
            )
            # Se o cliente já existia, mas o telefone foi atualizado no formulário, atualiza-o
            if not created and cliente.telefone != form_cliente.cleaned_data['telefone']:
                cliente.telefone = form_cliente.cleaned_data['telefone']
                cliente.save()
            
            # Salva a reserva
            reserva = form_reserva.save(commit=False)
            reserva.cliente = cliente
            reserva.save()
            
            # --- Enviar Mensagem de Confirmação via WhatsApp ---
            if enviar_confirmacao_whatsapp_evolution(reserva):
                messages.success(request, 'Reserva realizada e mensagem de confirmação enviada via WhatsApp!')
            else:
                messages.warning(request, 'Reserva realizada, mas não foi possível enviar a mensagem de confirmação via WhatsApp. Verifique o log do servidor.')
            
            return redirect('confirmacao')
    else:
        if data:
            form_reserva = ReservaForm(initial={'data_evento': data})
        else:
            form_reserva = ReservaForm()
        
        form_cliente = ClienteForm()
    
    contexto = {
        'form_cliente': form_cliente,
        'form_reserva': form_reserva
    }
    return render(request, 'reservas/fazer_reserva.html', contexto)

@login_required
def editar_reserva(request, reserva_id):
    """
    Função para editar uma reserva existente.
    """
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    
    if request.method == 'POST':
        form_reserva = ReservaForm(request.POST, instance=reserva)
        if form_reserva.is_valid():
            data_evento = form_reserva.cleaned_data['data_evento']
            horario_inicio = form_reserva.cleaned_data['horario_inicio']
            horario_fim = form_reserva.cleaned_data['horario_fim']

            reserva_existente = Reserva.objects.filter(data_evento=data_evento).filter(
                Q(horario_inicio__lt=horario_fim, horario_fim__gt=horario_inicio)
            ).exclude(pk=reserva_id).exists()

            if reserva_existente:
                messages.error(request, 'O horário escolhido já está reservado. Por favor, escolha outro período.')
                return render(request, 'reservas/editar_reserva.html', {
                    'form_reserva': form_reserva,
                    'reserva': reserva
                })

            form_reserva.save()
            messages.success(request, 'Reserva atualizada com sucesso!')
            return redirect('calendario')
    else:
        form_reserva = ReservaForm(instance=reserva)
    
    contexto = {
        'form_reserva': form_reserva,
        'reserva': reserva
    }
    return render(request, 'reservas/editar_reserva.html', contexto)

@login_required
def lista_reservas(request):
    """
    Função para listar todas as reservas.
    """
    reservas = Reserva.objects.all().order_by('-data_evento')
    contexto = {
        'reservas': reservas
    }
    return render(request, 'reservas/lista_reservas.html', contexto)

@login_required
def excluir_reserva(request, reserva_id):
    """
    Função para excluir uma reserva.
    """
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if request.method == 'POST':
        reserva.delete()
        return redirect('lista_reservas')
    
    return render(request, 'reservas/confirmar_exclusao.html', {'reserva': reserva})

@login_required
def gerenciar_pagamentos(request):
    """
    Lista as reservas com pagamentos pendentes que vencem em 3 dias ou menos.
    """
    agora = timezone.now().date()
    data_limite_pagamento = agora + timedelta(days=3)
    
    reservas_pendentes = Reserva.objects.filter(
        data_evento__lte=data_limite_pagamento,
        valor_total__gt=F('sinal_pago'),
        pago_integral=False
    ).annotate(
        saldo_restante=F('valor_total') - F('sinal_pago')
    ).order_by('data_evento')

    contexto = {
        'reservas_pendentes': reservas_pendentes
    }
    return render(request, 'reservas/gerenciar_pagamentos.html', contexto)

@login_required
def relatorio_faturamento(request):
    """
    Gera um relatório de faturamento mensal e total, somando apenas valores pagos.
    """
    faturamento_mensal = Reserva.objects.annotate(
        valor_pago_realizado=Case(
            When(pago_integral=True, then=F('valor_total')),
            default=F('sinal_pago'),
            output_field=DecimalField()
        )
    ).values(
        mes=ExtractMonth('data_evento'),
        ano=ExtractYear('data_evento')
    ).annotate(
        total_faturado=Sum('valor_pago_realizado')
    ).order_by('ano', 'mes')

    faturamento_geral = Reserva.objects.aggregate(
        total_geral=Sum(Case(
            When(pago_integral=True, then=F('valor_total')),
            default=F('sinal_pago'),
            output_field=DecimalField()
        ))
    )['total_geral'] or 0

    contexto = {
        'faturamento_mensal': faturamento_mensal,
        'faturamento_geral': faturamento_geral
    }
    return render(request, 'reservas/relatorio_faturamento.html', contexto)

@login_required
def marcar_como_pago(request, reserva_id):
    """
    Função para marcar uma reserva como totalmente paga (utilizada em gerenciar_pagamentos).
    """
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if request.method == 'POST':
        reserva.pago_integral = True
        reserva.sinal_pago = reserva.valor_total # Garante que o sinal pago seja igual ao total
        reserva.save()
        messages.success(request, 'O pagamento da reserva foi registrado com sucesso!')
    return redirect('gerenciar_pagamentos')

@login_required
def visualizar_reserva(request, reserva_id):
    """
    Função para visualizar os detalhes de uma reserva específica.
    """
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    return render(request, 'reservas/visualizar_reserva.html', {'reserva': reserva})

def confirmacao(request):
    """
    Página de confirmação de reserva.
    """
    return render(request, 'reservas/confirmacao.html')

@login_required
def pagar_restante_reserva(request, reserva_id):
    """
    Permite marcar o pagamento restante de uma reserva como concluído.
    """
    if request.method == 'POST':
        reserva = get_object_or_404(Reserva, pk=reserva_id)
        if not reserva.pago_integral:
            reserva.sinal_pago = reserva.valor_total
            reserva.pago_integral = True
            reserva.save()
            messages.success(request, f'O restante do pagamento da reserva ID {reserva.id} foi registrado com sucesso!')
        else:
            messages.warning(request, f'A reserva ID {reserva.id} já estava totalmente paga.')

    # Redireciona para a página de visualização da reserva, de onde o botão foi clicado
    return redirect('visualizar_reserva', reserva_id=reserva_id)