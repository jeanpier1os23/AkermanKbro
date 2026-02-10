from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView, View
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db.models import Q
from django.http import HttpResponseRedirect
from tesis.mixins import AdminRequiredMixin, LoginRequiredMessageMixin, TecnicoRequiredMixin
from .models import PerfilUsuario
from .forms import (
    UsuarioAdminForm, PerfilUsuarioForm, UsuarioTecnicoForm,
    PerfilUsuarioSimpleForm, FiltroUsuariosForm
)
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
# ==================== VISTAS DE AUTENTICACIÓN ====================

# En LoginView, simplifica la lógica:
class LoginView(TemplateView):
    template_name = 'usuarios/login.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Si ya está autenticado, redirigir al dashboard apropiado
        if request.user.is_authenticated:
            try:
                if request.user.perfilusuario.es_administrador():
                    return redirect('admin_dashboard')
                elif request.user.perfilusuario.es_tecnico():
                    return redirect('dashboard_predictivo')
                else:
                    return redirect('dashboard')
            except:
                return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def post(self, request):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f"¡Bienvenido {user.get_full_name() or user.username}!")
                    
                    # Redirigir según el rol
                    try:
                        if user.perfilusuario.es_administrador():
                            return redirect('admin_dashboard')
                        elif user.perfilusuario.es_tecnico():
                            return redirect('dashboard_predictivo')
                        else:
                            return redirect('dashboard')
                    except:
                        return redirect('dashboard')
                else:
                    messages.error(request, "Esta cuenta está desactivada. Contacta al administrador.")
            else:
                messages.error(request, "Usuario o contraseña incorrectos")
        else:
            messages.error(request, "Por favor, ingresa credenciales válidas")
        
        return render(request, self.template_name, {'form': form})
    
    def get(self, request):
        return render(request, self.template_name, {'form': AuthenticationForm()})

# ==================== VISTA DE LANDING PAGE (OPCIONAL) ====================

class LandingPageView(TemplateView):
    """Página de inicio para usuarios no autenticados"""
    template_name = 'usuarios/landing.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Si ya está autenticado, redirigir al dashboard
        if request.user.is_authenticated:
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

# ==================== VISTAS DE ADMINISTRADOR ====================

class AdminDashboardView(LoginRequiredMessageMixin, AdminRequiredMixin, TemplateView):
    template_name = 'admin/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Estadísticas para admin
        total_usuarios = User.objects.count()
        total_admins = PerfilUsuario.objects.filter(tipo_usuario='admin').count()
        total_tecnicos = PerfilUsuario.objects.filter(tipo_usuario='tecnico').count()
        total_usuarios_reg = PerfilUsuario.objects.filter(tipo_usuario='usuario').count()
        
        context.update({
            'total_usuarios': total_usuarios,
            'total_admins': total_admins,
            'total_tecnicos': total_tecnicos,
            'total_usuarios_reg': total_usuarios_reg,
            'usuarios_activos': User.objects.filter(is_active=True).count(),
            'usuarios_inactivos': User.objects.filter(is_active=False).count(),
        })
        
        return context

# ADMIN: Listar todos los usuarios (admin, técnicos, usuarios)
class AdminUsuarioListView(LoginRequiredMessageMixin, AdminRequiredMixin, ListView):
    model = User
    template_name = 'admin/usuario_list_admin.html'
    context_object_name = 'usuarios'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = User.objects.select_related('perfilusuario').all()
        
        # Aplicar filtros
        form = FiltroUsuariosForm(self.request.GET)
        if form.is_valid():
            tipo_usuario = form.cleaned_data.get('tipo_usuario')
            departamento = form.cleaned_data.get('departamento')
            estado = form.cleaned_data.get('estado')
            buscar = form.cleaned_data.get('buscar')
            
            if tipo_usuario:
                queryset = queryset.filter(perfilusuario__tipo_usuario=tipo_usuario)
            
            if departamento:
                queryset = queryset.filter(perfilusuario__departamento=departamento)
            
            if estado == 'activo':
                queryset = queryset.filter(is_active=True)
            elif estado == 'inactivo':
                queryset = queryset.filter(is_active=False)
            
            if buscar:
                queryset = queryset.filter(
                    Q(username__icontains=buscar) |
                    Q(first_name__icontains=buscar) |
                    Q(last_name__icontains=buscar) |
                    Q(email__icontains=buscar) |
                    Q(perfilusuario__dni__icontains=buscar) |
                    Q(perfilusuario__telefono__icontains=buscar)
                )
        
        return queryset.order_by('-date_joined')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_filtro'] = FiltroUsuariosForm(self.request.GET)
        context['es_admin'] = True
        return context

# ADMIN: Crear cualquier tipo de usuario
class AdminUsuarioCreateView(LoginRequiredMessageMixin, AdminRequiredMixin, CreateView):
    model = User
    form_class = UsuarioAdminForm
    template_name = 'admin/usuario_form_admin.html'
    success_url = reverse_lazy('admin_usuario_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['perfil_form'] = PerfilUsuarioForm(self.request.POST)
        else:
            context['perfil_form'] = PerfilUsuarioForm()
        return context
    
    def form_valid(self, form):
        context = self.get_context_data()
        perfil_form = context['perfil_form']
        
        if perfil_form.is_valid():
            self.object = form.save()
            perfil = perfil_form.save(commit=False)
            perfil.usuario = self.object
            perfil.save()
            
            messages.success(self.request, f"Usuario {self.object.username} creado exitosamente")
            return redirect(self.success_url)
        else:
            return self.render_to_response(self.get_context_data(form=form))

# ADMIN: Editar cualquier usuario
class AdminUsuarioUpdateView(LoginRequiredMessageMixin, AdminRequiredMixin, UpdateView):
    model = User
    form_class = UsuarioAdminForm
    template_name = 'admin/usuario_form_admin.html'
    success_url = reverse_lazy('admin_usuario_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['perfil_form'] = PerfilUsuarioForm(self.request.POST, instance=self.object.perfilusuario)
        else:
            context['perfil_form'] = PerfilUsuarioForm(instance=self.object.perfilusuario)
        return context
    
    def form_valid(self, form):
        context = self.get_context_data()
        perfil_form = context['perfil_form']
        
        if perfil_form.is_valid():
            self.object = form.save()
            perfil_form.save()
            
            messages.success(self.request, f"Usuario {self.object.username} actualizado exitosamente")
            return redirect(self.success_url)
        else:
            return self.render_to_response(self.get_context_data(form=form))

# ADMIN: Eliminar usuario (solo marcar como inactivo)
class AdminUsuarioDeleteView(LoginRequiredMessageMixin, AdminRequiredMixin, DeleteView):
    model = User
    template_name = 'admin/usuario_confirm_delete.html'
    success_url = reverse_lazy('admin_usuario_list')
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.is_active = False
        self.object.save()
        messages.success(request, f"Usuario {self.object.username} desactivado exitosamente")
        return redirect(self.success_url)

# ==================== VISTAS DE TÉCNICO ====================

# TÉCNICO: Listar técnicos y usuarios (no admins)
class TecnicoUsuarioListView(LoginRequiredMessageMixin, TecnicoRequiredMixin, ListView):
    model = User
    template_name = 'admin/usuario_list_tecnico.html'
    context_object_name = 'usuarios'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = User.objects.select_related('perfilusuario').filter(
            Q(perfilusuario__tipo_usuario='tecnico') |
            Q(perfilusuario__tipo_usuario='usuario')
        ).exclude(id=self.request.user.id)  # Excluir al propio técnico
        
        # Aplicar filtros
        form = FiltroUsuariosForm(self.request.GET)
        if form.is_valid():
            tipo_usuario = form.cleaned_data.get('tipo_usuario')
            departamento = form.cleaned_data.get('departamento')
            estado = form.cleaned_data.get('estado')
            buscar = form.cleaned_data.get('buscar')
            
            if tipo_usuario:
                queryset = queryset.filter(perfilusuario__tipo_usuario=tipo_usuario)
            
            if departamento:
                queryset = queryset.filter(perfilusuario__departamento=departamento)
            
            if estado == 'activo':
                queryset = queryset.filter(is_active=True)
            elif estado == 'inactivo':
                queryset = queryset.filter(is_active=False)
            
            if buscar:
                queryset = queryset.filter(
                    Q(username__icontains=buscar) |
                    Q(first_name__icontains=buscar) |
                    Q(last_name__icontains=buscar) |
                    Q(email__icontains=buscar) |
                    Q(perfilusuario__dni__icontains=buscar) |
                    Q(perfilusuario__telefono__icontains=buscar)
                )
        
        return queryset.order_by('-date_joined')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_filtro'] = FiltroUsuariosForm(self.request.GET)
        context['es_admin'] = False
        return context

# TÉCNICO: Crear solo usuarios (no técnicos ni admins)
class TecnicoUsuarioCreateView(LoginRequiredMessageMixin, TecnicoRequiredMixin, CreateView):
    model = User
    form_class = UsuarioTecnicoForm
    template_name = 'admin/usuario_form_tecnico.html'
    success_url = reverse_lazy('tecnico_usuario_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['perfil_form'] = PerfilUsuarioSimpleForm(self.request.POST)
        else:
            context['perfil_form'] = PerfilUsuarioSimpleForm()
        return context
    
    def form_valid(self, form):
        context = self.get_context_data()
        perfil_form = context['perfil_form']
        
        if perfil_form.is_valid():
            self.object = form.save()
            perfil = perfil_form.save(commit=False)
            perfil.usuario = self.object
            perfil.tipo_usuario = 'usuario'  # Siempre crear como usuario
            perfil.save()
            
            messages.success(self.request, f"Usuario {self.object.username} creado exitosamente")
            return redirect(self.success_url)
        else:
            return self.render_to_response(self.get_context_data(form=form))

# TÉCNICO: Editar solo usuarios (no puede cambiar tipo)
class TecnicoUsuarioUpdateView(LoginRequiredMessageMixin, TecnicoRequiredMixin, UpdateView):
    model = User
    form_class = UsuarioTecnicoForm
    template_name = 'admin/usuario_form_tecnico_edit.html'  # Nuevo template para edición
    success_url = reverse_lazy('tecnico_usuario_list')
    
    def get_queryset(self):
        # Solo puede editar usuarios de tipo 'usuario' que estén activos
        return User.objects.filter(
            perfilusuario__tipo_usuario='usuario',
            is_active=True
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['perfil_form'] = PerfilUsuarioSimpleForm(
                self.request.POST, 
                instance=self.object.perfilusuario
            )
        else:
            context['perfil_form'] = PerfilUsuarioSimpleForm(instance=self.object.perfilusuario)
        
        # Agregar información del usuario para el template
        context['usuario'] = self.object
        return context
    
    def form_valid(self, form):
        context = self.get_context_data()
        perfil_form = context['perfil_form']
        
        if perfil_form.is_valid():
            # Verificar que el usuario sigue siendo de tipo 'usuario'
            perfil = self.object.perfilusuario
            if perfil.tipo_usuario != 'usuario':
                messages.error(self.request, "No tienes permisos para editar este tipo de usuario")
                return redirect(self.success_url)
            
            # No permitir cambiar el username si ya existe otro con el mismo
            nuevo_username = form.cleaned_data.get('username')
            if nuevo_username != self.object.username:
                if User.objects.filter(username=nuevo_username).exclude(id=self.object.id).exists():
                    messages.error(self.request, "El nombre de usuario ya está en uso")
                    return self.render_to_response(self.get_context_data(form=form))
            
            # Verificar si se está cambiando la contraseña
            new_password = self.request.POST.get('new_password')
            if new_password:
                confirm_password = self.request.POST.get('confirm_password')
                if new_password == confirm_password:
                    if len(new_password) >= 8:
                        self.object.set_password(new_password)
                    else:
                        messages.error(self.request, "La contraseña debe tener al menos 8 caracteres")
                        return self.render_to_response(self.get_context_data(form=form))
                else:
                    messages.error(self.request, "Las contraseñas no coinciden")
                    return self.render_to_response(self.get_context_data(form=form))
        
        # Guardar cambios
        self.object = form.save()
        perfil_form.save()
        
        if messages.success(self.request, f"Usuario {self.object.username} actualizado exitosamente"):
            return redirect(self.success_url)
        else:
            return self.render_to_response(self.get_context_data(form=form))
    
    def get(self, request, *args, **kwargs):
        try:
            self.object = self.get_object()
        except:
            messages.error(request, "Usuario no encontrado o no tienes permisos para editarlo")
            return redirect(self.success_url)
        
        # Verificar permisos adicionales
        if not self.object.is_active:
            messages.error(request, "No puedes editar usuarios inactivos")
            return redirect(self.success_url)
        
        if not hasattr(self.object, 'perfilusuario') or self.object.perfilusuario.tipo_usuario != 'usuario':
            messages.error(request, "Solo puedes editar usuarios regulares")
            return redirect(self.success_url)
        
        return super().get(request, *args, **kwargs)

# ==================== VISTAS COMUNES ====================

class PerfilView(LoginRequiredMessageMixin, TemplateView):
    template_name = 'usuarios/perfil.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['perfil'] = self.request.user.perfilusuario
        except:
            context['perfil'] = None
        return context

class CambiarPasswordView(LoginRequiredMessageMixin, TemplateView):
    template_name = 'usuarios/cambiar_password.html'
    
    def post(self, request):
        usuario = request.user
        password_actual = request.POST.get('current_password')
        nueva_password = request.POST.get('new_password')
        confirmar_password = request.POST.get('confirm_password')
        
        # Verificar contraseña actual
        if not usuario.check_password(password_actual):
            messages.error(request, "La contraseña actual es incorrecta")
            return render(request, self.template_name)
        
        # Verificar que las nuevas contraseñas coincidan
        if nueva_password != confirmar_password:
            messages.error(request, "Las nuevas contraseñas no coinciden")
            return render(request, self.template_name)
        
        # Verificar longitud mínima
        if len(nueva_password) < 8:
            messages.error(request, "La nueva contraseña debe tener al menos 8 caracteres")
            return render(request, self.template_name)
        
        # Cambiar contraseña
        usuario.set_password(nueva_password)
        usuario.save()
        
        # Re-autenticar al usuario
        from django.contrib.auth import update_session_auth_hash
        update_session_auth_hash(request, usuario)
        
        messages.success(request, "¡Contraseña cambiada exitosamente!")
        return redirect('perfil')
    
    def get(self, request):
        return render(request, self.template_name)

# Vista dinámica que redirige según el rol
class GestionUsuariosView(LoginRequiredMessageMixin, View):
    def get(self, request):
        # Redirigir según el rol del usuario
        try:
            if request.user.perfilusuario.es_administrador():
                return redirect('admin_usuario_list')
            elif request.user.perfilusuario.es_tecnico():
                return redirect('tecnico_usuario_list')
            else:
                messages.error(request, "No tienes permisos para acceder a esta página")
                return redirect('dashboard')
        except:
            messages.error(request, "No tienes permisos para acceder a esta página")
            return redirect('dashboard')

# ==================== FUNCIÓN PARA ACTIVAR USUARIOS ====================

@login_required
def activar_usuario(request, pk):
    if not request.user.perfilusuario.es_administrador():
        messages.error(request, "No tienes permisos para esta acción")
        return redirect('admin_usuario_list')
    
    usuario = get_object_or_404(User, pk=pk)
    usuario.is_active = True
    usuario.save()
    messages.success(request, f"Usuario {usuario.username} activado exitosamente")
    return redirect('admin_usuario_list')