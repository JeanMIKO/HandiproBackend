from django.contrib import admin
from .models import PointEntreprise, OffreEmploi, AmenagementPoste, Candidature

@admin.register(PointEntreprise)
class PointEntrepriseAdmin(admin.ModelAdmin):
    list_display = ('nom_entreprise', 'utilisateur', 'secteur_activite', 'score_inclusivite', 'est_valide')
    list_filter = ('secteur_activite', 'taille_entreprise', 'est_valide')
    search_fields = ('nom_entreprise', 'utilisateur__email')

@admin.register(OffreEmploi)
class OffreEmploiAdmin(admin.ModelAdmin):
    list_display = ('titre_poste', 'entreprise', 'type_contrat', 'est_active', 'est_valide', 'date_publication')
    list_filter = ('type_contrat', 'niveau_adaptation', 'est_active', 'est_valide')
    search_fields = ('titre_poste', 'entreprise__nom_entreprise', 'description')

@admin.register(AmenagementPoste)
class AmenagementPosteAdmin(admin.ModelAdmin):
    list_display = ('type_amenagement', 'offre', 'categorie', 'statut_disponibilite')
    list_filter = ('categorie', 'statut_disponibilite')
    search_fields = ('type_amenagement', 'offre__titre_poste')

@admin.register(Candidature)
class CandidatureAdmin(admin.ModelAdmin):
    list_display = ('professionnel', 'offre', 'statut', 'date_candidature', 'score_matching')
    list_filter = ('statut',)
    search_fields = ('professionnel__email', 'offre__titre_poste')