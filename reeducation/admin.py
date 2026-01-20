from django.contrib import admin
from .models import ProgrammeReeducation, Exercice, AttributionProgramme, RealisationExercice

@admin.register(ProgrammeReeducation)
class ProgrammeReeducationAdmin(admin.ModelAdmin):
    list_display = ('titre', 'createur', 'niveau_difficulte', 'statut', 'est_public', 'date_creation')
    list_filter = ('statut', 'niveau_difficulte', 'est_public')
    search_fields = ('titre', 'description', 'createur__email')
    filter_horizontal = ()

@admin.register(Exercice)
class ExerciceAdmin(admin.ModelAdmin):
    list_display = ('titre', 'programme', 'createur', 'type_exercice', 'est_valide')
    list_filter = ('type_exercice', 'est_valide', 'est_public')
    search_fields = ('titre', 'description', 'createur__email')

@admin.register(AttributionProgramme)
class AttributionProgrammeAdmin(admin.ModelAdmin):
    list_display = ('patient', 'programme', 'therapeute', 'statut', 'progression')
    list_filter = ('statut',)
    search_fields = ('patient__email', 'therapeute__email', 'programme__titre')

@admin.register(RealisationExercice)
class RealisationExerciceAdmin(admin.ModelAdmin):
    list_display = ('patient', 'exercice', 'date_realisation', 'est_complete')
    list_filter = ('est_complete', 'est_valide')
    search_fields = ('patient__email', 'exercice__titre')