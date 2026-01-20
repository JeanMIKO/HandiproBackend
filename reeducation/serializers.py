from rest_framework import serializers
from .models import ProgrammeReeducation, Exercice, AttributionProgramme, RealisationExercice
from users.serializers import UserSerializer


class ExerciceSerializer(serializers.ModelSerializer):
    createur_nom = serializers.CharField(source='createur.nom_complet', read_only=True)
    type_exercice_display = serializers.CharField(source='get_type_exercice_display', read_only=True)
    programme_titre = serializers.CharField(source='programme.titre', read_only=True)
    
    class Meta:
        model = Exercice
        fields = '__all__'
        read_only_fields = [
            'id', 'createur', 'date_creation', 'date_modification',
            'nombre_vues', 'nombre_realisations'
        ]


class ProgrammeReeducationSerializer(serializers.ModelSerializer):
    createur_nom = serializers.CharField(source='createur.nom_complet', read_only=True)
    niveau_difficulte_display = serializers.CharField(source='get_niveau_difficulte_display', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    exercices = ExerciceSerializer(many=True, read_only=True)
    exercices_count = serializers.IntegerField(source='exercices.count', read_only=True)
    
    class Meta:
        model = ProgrammeReeducation
        fields = '__all__'
        read_only_fields = [
            'id', 'createur', 'date_creation', 'date_modification',
            'nombre_vues', 'nombre_attributions'
        ]


class AttributionProgrammeSerializer(serializers.ModelSerializer):
    patient_nom = serializers.CharField(source='patient.nom_complet', read_only=True)
    therapeute_nom = serializers.CharField(source='therapeute.nom_complet', read_only=True)
    programme_titre = serializers.CharField(source='programme.titre', read_only=True)
    programme_details = ProgrammeReeducationSerializer(source='programme', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    
    class Meta:
        model = AttributionProgramme
        fields = '__all__'
        read_only_fields = ['id', 'date_attribution', 'date_modification', 'progression']


class RealisationExerciceSerializer(serializers.ModelSerializer):
    patient_nom = serializers.CharField(source='patient.nom_complet', read_only=True)
    exercice_titre = serializers.CharField(source='exercice.titre', read_only=True)
    exercice_details = ExerciceSerializer(source='exercice', read_only=True)
    attribution_details = AttributionProgrammeSerializer(source='attribution', read_only=True)
    
    class Meta:
        model = RealisationExercice
        fields = '__all__'
        read_only_fields = ['id', 'patient', 'date_saisie', 'date_modification']


# Serializers pour les statistiques
class ProgrammeStatsSerializer(serializers.Serializer):
    programme_id = serializers.UUIDField()
    programme_titre = serializers.CharField()
    nombre_attributions = serializers.IntegerField()
    taux_completion_moyen = serializers.FloatField()
    progression_moyenne = serializers.FloatField()


class ExerciceStatsSerializer(serializers.Serializer):
    exercice_id = serializers.UUIDField()
    exercice_titre = serializers.CharField()
    type_exercice = serializers.CharField()
    nombre_realisations = serializers.IntegerField()
    difficulte_moyenne = serializers.FloatField()
    douleur_moyenne = serializers.FloatField()


class PatientProgressionSerializer(serializers.Serializer):
    date = serializers.DateField()
    progression = serializers.FloatField()
    exercices_completes = serializers.IntegerField()
    duree_totale = serializers.IntegerField()