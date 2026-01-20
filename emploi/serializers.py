from rest_framework import serializers
from .models import PointEntreprise, OffreEmploi, AmenagementPoste, Candidature
from users.serializers import UserSerializer, ProfilProfessionnelSerializer


class PointEntrepriseSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source='utilisateur.nom_complet', read_only=True)
    secteur_activite_display = serializers.CharField(source='get_secteur_activite_display', read_only=True)
    taille_entreprise_display = serializers.CharField(source='get_taille_entreprise_display', read_only=True)
    
    class Meta:
        model = PointEntreprise
        fields = '__all__'
        read_only_fields = [
            'id', 'utilisateur', 'date_creation', 'date_modification',
            'score_inclusivite', 'nb_embauches_ph', 'est_valide', 'date_validation'
        ]


class AmenagementPosteSerializer(serializers.ModelSerializer):
    categorie_display = serializers.CharField(source='get_categorie_display', read_only=True)
    statut_disponibilite_display = serializers.CharField(
        source='get_statut_disponibilite_display',
        read_only=True
    )
    
    class Meta:
        model = AmenagementPoste
        fields = '__all__'
        read_only_fields = ['id', 'offre', 'date_creation', 'date_modification']


class OffreEmploiSerializer(serializers.ModelSerializer):
    entreprise_nom = serializers.CharField(source='entreprise.nom_entreprise', read_only=True)
    entreprise_details = PointEntrepriseSerializer(source='entreprise', read_only=True)
    type_contrat_display = serializers.CharField(source='get_type_contrat_display', read_only=True)
    niveau_adaptation_display = serializers.CharField(source='get_niveau_adaptation_display', read_only=True)
    
    # Relations
    amenagements = AmenagementPosteSerializer(many=True, read_only=True)
    candidatures_count = serializers.IntegerField(source='candidatures.count', read_only=True)
    
    # Champs calculés
    est_expiree = serializers.BooleanField(read_only=True)
    jours_restants = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = OffreEmploi
        fields = '__all__'
        read_only_fields = [
            'id', 'entreprise', 'date_publication', 'date_creation', 'date_modification',
            'nombre_vues', 'nombre_candidatures', 'est_valide'
        ]


class CandidatureSerializer(serializers.ModelSerializer):
    professionnel_nom = serializers.CharField(source='professionnel.nom_complet', read_only=True)
    professionnel_details = UserSerializer(source='professionnel', read_only=True)
    offre_titre = serializers.CharField(source='offre.titre_poste', read_only=True)
    offre_details = OffreEmploiSerializer(source='offre', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    
    # Profil professionnel du candidat
    profil_professionnel = serializers.SerializerMethodField()
    
    class Meta:
        model = Candidature
        fields = '__all__'
        read_only_fields = [
            'id', 'professionnel', 'offre', 'date_candidature',
            'date_modification', 'score_matching'
        ]
    
    def get_profil_professionnel(self, obj):
        try:
            profil = obj.professionnel.profil_professionnel
            return ProfilProfessionnelSerializer(profil).data
        except:
            return None
    
    def create(self, validated_data):
        user = self.context['request'].user
        if user.role != 'patient':
            raise serializers.ValidationError("Seuls les patients peuvent postuler")
        
        # Vérifier qu'il n'a pas déjà postulé
        offre = validated_data['offre']
        if Candidature.objects.filter(professionnel=user, offre=offre).exists():
            raise serializers.ValidationError("Vous avez déjà postulé à cette offre")
        
        validated_data['professionnel'] = user
        return super().create(validated_data)


# Serializers pour les statistiques
class OffreStatsSerializer(serializers.Serializer):
    offre_id = serializers.UUIDField()
    titre_poste = serializers.CharField()
    entreprise_nom = serializers.CharField()
    nombre_vues = serializers.IntegerField()
    nombre_candidatures = serializers.IntegerField()
    taux_conversion = serializers.FloatField()


class EntrepriseStatsSerializer(serializers.Serializer):
    entreprise_id = serializers.UUIDField()
    entreprise_nom = serializers.CharField()
    nombre_offres = serializers.IntegerField()
    nombre_candidatures = serializers.IntegerField()
    score_inclusivite = serializers.IntegerField()


class MatchingScoreSerializer(serializers.Serializer):
    candidature_id = serializers.UUIDField()
    professionnel_nom = serializers.CharField()
    offre_titre = serializers.CharField()
    score_matching = serializers.IntegerField()
    competences_correspondantes = serializers.ListField(child=serializers.CharField())