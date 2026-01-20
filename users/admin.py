from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, ProfilHandicap, ProfilTherapeute, ProfilProfessionnel, PatientTherapeute

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'role', 'est_valide', 'est_actif', 'date_inscription')
    list_filter = ('role', 'est_valide', 'est_actif')
    search_fields = ('email', 'username', 'prenom', 'nom')
    ordering = ('-date_inscription',)
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Informations personnelles', {'fields': ('username', 'prenom', 'nom', 'telephone', 'photo_profil')}),
        ('Informations complémentaires', {'fields': ('adresse', 'ville', 'pays', 'date_naissance')}),
        ('Permissions', {'fields': ('role', 'est_valide', 'est_actif', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Dates importantes', {'fields': ('last_login', 'date_inscription')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2', 'role'),
        }),
    )

@admin.register(ProfilHandicap)
class ProfilHandicapAdmin(admin.ModelAdmin):
    list_display = ('utilisateur', 'type_handicap', 'niveau_autonomie', 'date_creation')
    search_fields = ('utilisateur__email', 'utilisateur__username', 'nom_handicap')

@admin.register(ProfilTherapeute)
class ProfilTherapeuteAdmin(admin.ModelAdmin):
    list_display = ('utilisateur', 'specialite', 'numero_licence', 'est_valide')
    list_filter = ('specialite', 'est_valide')
    search_fields = ('utilisateur__email', 'numero_licence', 'etablissement_attache')

@admin.register(ProfilProfessionnel)
class ProfilProfessionnelAdmin(admin.ModelAdmin):
    list_display = ('utilisateur', 'type_contrat_prefere', 'en_recherche', 'date_creation')
    list_filter = ('type_contrat_prefere', 'en_recherche')

@admin.register(PatientTherapeute)
class PatientTherapeuteAdmin(admin.ModelAdmin):
    list_display = ('patient', 'therapeute', 'date_debut', 'est_actif')
    list_filter = ('est_actif', 'frequence_suivi')
    search_fields = ('patient__email', 'therapeute__email')