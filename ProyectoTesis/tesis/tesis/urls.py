from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView
from mantenimiento.views import (
    DashboardView, BasedatosListView, 
    PredictorMantenimientoView, EntrenarModeloView,
    DashboardPredictivoView, EquipoListView, 
    ReportesView, ValidacionPilotoView
)
from usuarios.views import (
    LoginView, AdminDashboardView, PerfilView,
    CambiarPasswordView, GestionUsuariosView,
    # Vistas de administrador
    AdminUsuarioListView, AdminUsuarioCreateView,
    AdminUsuarioUpdateView, AdminUsuarioDeleteView,
    activar_usuario,
    # Vistas de técnico
    TecnicoUsuarioListView, TecnicoUsuarioCreateView,
    TecnicoUsuarioUpdateView,
)

urlpatterns = [
    # Django Admin
    path('admin/', admin.site.urls),
    
    # Página de inicio - Redirige al login
    path('', RedirectView.as_view(pattern_name='login', permanent=False), name='home'),
    
    # Autenticación
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Dashboard principal (solo accesible si está autenticado)
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('dashboard-predictivo/', DashboardPredictivoView.as_view(), name='dashboard_predictivo'),
    
    # Gestión de usuarios (redirección dinámica según rol)
    path('gestion-usuarios/', GestionUsuariosView.as_view(), name='gestion_usuarios'),
    
    # Vistas de ADMIN para gestión de usuarios
    path('admin-usuarios/', AdminUsuarioListView.as_view(), name='admin_usuario_list'),
    path('admin-usuarios/nuevo/', AdminUsuarioCreateView.as_view(), name='admin_usuario_create'),
    path('admin-usuarios/editar/<int:pk>/', AdminUsuarioUpdateView.as_view(), name='admin_usuario_edit'),
    path('admin-usuarios/eliminar/<int:pk>/', AdminUsuarioDeleteView.as_view(), name='admin_usuario_delete'),
    path('admin-usuarios/activar/<int:pk>/', activar_usuario, name='activar_usuario'),
    
    # Vistas de TÉCNICO para gestión de usuarios
    path('tecnico-usuarios/', TecnicoUsuarioListView.as_view(), name='tecnico_usuario_list'),
    path('tecnico-usuarios/nuevo/', TecnicoUsuarioCreateView.as_view(), name='tecnico_usuario_create'),
    path('tecnico-usuarios/editar/<int:pk>/', TecnicoUsuarioUpdateView.as_view(), name='tecnico_usuario_edit'),
    
    # Dashboard de administración
    path('admin-dashboard/', AdminDashboardView.as_view(), name='admin_dashboard'),
    
    # Mantenimiento
    path('pedidos/', BasedatosListView.as_view(), name='basedatos_list'),
    path('predictor/', PredictorMantenimientoView.as_view(), name='predictor'),
    path('entrenar-modelo/', EntrenarModeloView.as_view(), name='entrenar_modelo'),
    
    # Nuevas vistas
    path('equipos/', EquipoListView.as_view(), name='equipo_list'),
    path('reportes/', ReportesView.as_view(), name='reportes'),
    path('validacion-piloto/', ValidacionPilotoView.as_view(), name='validacion_piloto'),
    
    # Perfil de usuario
    path('perfil/', PerfilView.as_view(), name='perfil'),
    path('cambiar-password/', CambiarPasswordView.as_view(), name='cambiar_password'),
]