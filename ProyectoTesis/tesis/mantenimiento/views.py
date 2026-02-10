from django.shortcuts import render, redirect
from django.views.generic import ListView, TemplateView, View
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from tesis.mixins import LoginRequiredMessageMixin, AdminRequiredMixin, TecnicoRequiredMixin
from django.db import connection
from django.db.models import Sum, Count, Avg, Q
from .models import Basedatos
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
import json
from datetime import datetime, timedelta
import pickle
import os
from django.conf import settings
from .ml_model import ModeloPredictivo
from django.contrib.auth.decorators import login_required
import warnings
warnings.filterwarnings('ignore')

# ==================== VISTAS EXISTENTES (MANTENER) ====================

class DashboardView(LoginRequiredMessageMixin, TemplateView):
    template_name = 'mantenimiento/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        try:
            # Obtener tipo de usuario
            context['es_admin'] = self.request.user.perfilusuario.es_administrador()
            context['es_tecnico'] = self.request.user.perfilusuario.es_tecnico()
        except:
            context['es_admin'] = False
            context['es_tecnico'] = False
        
        try:
            # Estadísticas básicas
            total_pedidos = Basedatos.objects.count()
            ventas_totales = Basedatos.objects.aggregate(
                total=Sum('total_pagar')
            )['total'] or 0
            
            promedio_venta = ventas_totales / total_pedidos if total_pedidos > 0 else 0
            clientes_unicos = Basedatos.objects.values('cliente').distinct().count()
            
            # Últimos 10 pedidos
            ultimos_pedidos = Basedatos.objects.all().order_by('-fecha_compra')[:10]
            
            context.update({
                'total_pedidos': total_pedidos,
                'ventas_totales': round(ventas_totales, 2),
                'promedio_venta': round(promedio_venta, 2),
                'clientes_unicos': clientes_unicos,
                'ultimos_pedidos': ultimos_pedidos,
                'hoy': datetime.now().strftime('%d/%m/%Y')
            })
            
        except Exception as e:
            context['error_db'] = f"Error conectando a la base de datos: {str(e)}"
            
        return context

class BasedatosListView(LoginRequiredMessageMixin, TecnicoRequiredMixin, ListView):
    model = Basedatos
    template_name = 'mantenimiento/basedatos_list.html'
    context_object_name = 'pedidos'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtros
        estado = self.request.GET.get('estado')
        categoria = self.request.GET.get('categoria')
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')
        
        if estado:
            queryset = queryset.filter(estado_pedido=estado)
        if categoria:
            queryset = queryset.filter(categoria=categoria)
        if fecha_inicio:
            queryset = queryset.filter(fecha_compra__gte=fecha_inicio)
        if fecha_fin:
            queryset = queryset.filter(fecha_compra__lte=fecha_fin)
            
        return queryset.order_by('-fecha_compra')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Obtener valores únicos para los filtros
        try:
            context['categorias'] = Basedatos.objects.values_list(
                'categoria', flat=True
            ).distinct().order_by('categoria')
            
            context['estados'] = Basedatos.objects.values_list(
                'estado_pedido', flat=True
            ).distinct().order_by('estado_pedido')
            
        except Exception as e:
            context['categorias'] = []
            context['estados'] = []
            
        return context

class PredictorMantenimientoView(LoginRequiredMessageMixin, TecnicoRequiredMixin, TemplateView):
    template_name = 'mantenimiento/predictor.html'
    
    @login_required
    def predictor_view(request):
        modelo = ModeloPredictivo()
        metricas = modelo.obtener_metricas()

        contexto = {
            'modelo_cargado': metricas['entrenado'],
            'accuracy': round(metricas['accuracy'] * 100, 2) if metricas['entrenado'] else None,
            'fecha_entrenamiento': metricas['fecha_entrenamiento'],
            'predicciones': modelo.predecir_todos() if metricas['entrenado'] else [],
            'mensaje': 'El modelo aún no ha sido entrenado'
        }

        return render(request, 'mantenimiento/predictor.html', contexto)

from .ml_model import ModeloPredictivo

class EntrenarModeloView(LoginRequiredMessageMixin, TecnicoRequiredMixin, View):

    def get(self, request):
        modelo = ModeloPredictivo()
        exito = modelo.entrenar_modelo()

        if not exito:
            messages.error(request, "No se pudo entrenar el modelo (datos insuficientes)")
            return redirect('predictor')

        messages.success(
            request,
            f"✅ Modelo entrenado correctamente. Precisión: {round(modelo.accuracy * 100, 2)}%"
        )
        return redirect('predictor')

# ==================== NUEVAS VISTAS (SIMPLIFICADAS) ====================

class DashboardPredictivoView(LoginRequiredMessageMixin, TecnicoRequiredMixin, TemplateView):
    template_name = 'mantenimiento/dashboard.html'  # Usar dashboard existente por ahora
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        try:
            # Estadísticas básicas
            total_pedidos = Basedatos.objects.count()
            ventas_totales = Basedatos.objects.aggregate(
                total=Sum('total_pagar')
            )['total'] or 0
            
            context.update({
                'total_pedidos': total_pedidos,
                'ventas_totales': round(ventas_totales, 2),
                'hoy': datetime.now().strftime('%d/%m/%Y'),
                'precision_modelo': 97.91,  # Valor fijo por ahora
            })
            
        except Exception as e:
            context['error_db'] = f"Error: {str(e)}"
            
        return context

# ==================== VISTAS SIMPLIFICADAS (TEMPORALES) ====================

class EquipoListView(LoginRequiredMessageMixin, TecnicoRequiredMixin, TemplateView):
    template_name = 'mantenimiento/equipo_list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['mensaje'] = "Módulo de equipos en desarrollo"
        return context

class ReportesView(LoginRequiredMessageMixin, TecnicoRequiredMixin, TemplateView):
    template_name = 'mantenimiento/reportes.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['mensaje'] = "Módulo de reportes en desarrollo"
        return context

class ValidacionPilotoView(LoginRequiredMessageMixin, AdminRequiredMixin, TemplateView):
    template_name = 'mantenimiento/validacion_piloto.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Datos de ejemplo para validación
        context.update({
            'precision_modelo': 97.91,
            'reduccion_costos': 35.5,
            'reduccion_fallas': 42.3,
            'reduccion_tiempo_parada': 48.7,
            'cumple_objetivos': {
                'detalle': {
                    'precision_85': True,
                    'reduccion_costos_20': True,
                    'reduccion_fallas_25': True,
                },
                'cumplidos': 3,
                'total': 3,
                'porcentaje': 100
            }
        })
        
        return context