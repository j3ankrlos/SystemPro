from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from .models import CustomUser, Role
from .forms import CustomUserCreationForm, CustomUserUpdateForm, RolePermissionsForm, UserProfileUpdateForm, EmployeeProfileUpdateForm, VetProfileUpdateForm
from django.contrib import messages
from django.http import JsonResponse
from personnel.models import Employee

class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and (self.request.user.fk_rol_id == 1 or self.request.user.is_superuser)

# --- Role Management Views ---

class RoleListView(LoginRequiredMixin, AdminRequiredMixin, ListView):
    model = Role
    template_name = 'authentication/role_list.html'
    context_object_name = 'roles'
    ordering = ['id']

class RoleCreateView(LoginRequiredMixin, AdminRequiredMixin, CreateView):
    model = Role
    form_class = RolePermissionsForm
    template_name = 'authentication/role_form.html'
    success_url = reverse_lazy('authentication:manage_roles')

    def form_valid(self, form):
        messages.success(self.request, "Rol creado exitosamente.")
        return super().form_valid(form)

class RoleUpdateView(LoginRequiredMixin, AdminRequiredMixin, UpdateView):
    model = Role
    form_class = RolePermissionsForm
    template_name = 'authentication/role_form.html'
    success_url = reverse_lazy('authentication:manage_roles')

    def form_valid(self, form):
        messages.success(self.request, "Rol actualizado exitosamente.")
        return super().form_valid(form)

class RoleDeleteView(LoginRequiredMixin, AdminRequiredMixin, DeleteView):
    model = Role
    template_name = 'authentication/role_confirm_delete.html'
    success_url = reverse_lazy('authentication:manage_roles')

    def post(self, request, *args, **kwargs):
        role = self.get_object()
        if role.users.exists():
            messages.error(request, f"No se puede eliminar el rol '{role.name}' porque tiene usuarios asociados.")
            return redirect('authentication:manage_roles')
        messages.warning(request, f"El rol '{role.name}' ha sido eliminado.")
        return super().post(request, *args, **kwargs)

# --- User Management Views ---

class UserListView(LoginRequiredMixin, AdminRequiredMixin, ListView):
    model = CustomUser
    template_name = 'authentication/user_list.html'
    context_object_name = 'users'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(username__icontains=query)
        return queryset.order_by('username')

class UserCreateView(LoginRequiredMixin, AdminRequiredMixin, CreateView):
    model = CustomUser
    form_class = CustomUserCreationForm
    template_name = 'authentication/user_form.html'
    success_url = reverse_lazy('authentication:user_list')

    def form_valid(self, form):
        messages.success(self.request, "Usuario creado exitosamente.")
        return super().form_valid(form)

class UserUpdateView(LoginRequiredMixin, AdminRequiredMixin, UpdateView):
    model = CustomUser
    form_class = CustomUserUpdateForm
    template_name = 'authentication/user_form.html'
    success_url = reverse_lazy('authentication:user_list')

    def form_valid(self, form):
        messages.success(self.request, "Usuario actualizado exitosamente.")
        return super().form_valid(form)

class UserDeleteView(LoginRequiredMixin, AdminRequiredMixin, DeleteView):
    model = CustomUser
    template_name = 'authentication/user_confirm_delete.html'
    success_url = reverse_lazy('authentication:user_list')

    def post(self, request, *args, **kwargs):
        user = self.get_object()
        user.is_active = False
        user.save()
        messages.warning(request, f"El usuario {user.username} ha sido desactivado.")
        return redirect(self.success_url)

def get_employee_details(request):
    employee_id = request.GET.get('employee_id')
    if not employee_id:
        return JsonResponse({'valid': False})
    
    try:
        employee = Employee.objects.get(pk=employee_id)
        # Handle cases where names might be empty or single words
        first_name = employee.first_name.split()[0] if employee.first_name else ""
        last_name = employee.last_name.split()[0] if employee.last_name else ""
        
        short_name = f"{first_name} {last_name}"
        
        # Username Generation
        if first_name and last_name:
            base_username = f"{first_name[0].upper()}{last_name.capitalize()}"
            username = base_username
            
            # Check for duplicates (excluding current user if editing, though this is mostly for creation)
            if CustomUser.objects.filter(username=username).exists():
                username = f"{first_name[0].upper()}.{last_name.capitalize()}"
        else:
            username = ""
            
        return JsonResponse({
            'valid': True,
            'short_name': short_name,
            'username': username,
            'first_name': first_name,
            'last_name': last_name
        })
    except Employee.DoesNotExist:
        return JsonResponse({'valid': False})


# --- User Profile Views ---

class ProfileDetailView(LoginRequiredMixin, DetailView):
    """Allows users to view their own profile only."""
    model = CustomUser
    template_name = 'authentication/profile_detail.html'
    context_object_name = 'profile_user'

    def get_object(self):
        # Always return the currently logged-in user
        return self.request.user

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['employee'] = getattr(self.request.user, 'fk_id_personal', None)
        return ctx


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Allows users to edit their own profile only."""
    model = CustomUser
    form_class = UserProfileUpdateForm
    template_name = 'authentication/profile_form.html'
    success_url = reverse_lazy('authentication:profile')

    def get_object(self):
        # Always return the currently logged-in user — prevents editing others
        return self.request.user

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        employee = self.request.user.fk_id_personal
        is_vet = bool(self.request.user.fk_rol and 'Veterinario' in (self.request.user.fk_rol.name or ''))
        if self.request.POST:
            ctx['employee_form'] = EmployeeProfileUpdateForm(self.request.POST, self.request.FILES, instance=employee)
            if is_vet and employee:
                ctx['vet_form'] = VetProfileUpdateForm(self.request.POST, self.request.FILES, instance=employee)
        else:
            ctx['employee_form'] = EmployeeProfileUpdateForm(instance=employee)
            if is_vet and employee:
                ctx['vet_form'] = VetProfileUpdateForm(instance=employee)
        ctx['is_vet'] = is_vet
        return ctx

    def form_valid(self, form):
        ctx = self.get_context_data()
        employee_form = ctx['employee_form']
        vet_form = ctx.get('vet_form')

        if employee_form.is_valid() and (vet_form is None or vet_form.is_valid()):
            form.save()
            employee_form.save()
            if vet_form:
                vet_form.save()
            messages.success(self.request, "¡Tu perfil ha sido actualizado exitosamente! 🎉")
            return redirect(self.success_url)
        else:
            return self.form_invalid(form)
