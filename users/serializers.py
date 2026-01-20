from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, ProfilHandicap, ProfilTherapeute, ProfilProfessionnel, PatientTherapeute


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display_fr', read_only=True)
    nom_complet = serializers.CharField(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'nom_complet', 'prenom', 'nom',
            'telephone', 'role', 'role_display', 'date_inscription',
            'est_valide', 'est_actif', 'date_naissance', 'adresse',
            'ville', 'pays', 'photo_profil', 'is_staff'
        ]
        read_only_fields = ['date_inscription', 'est_valide', 'est_actif', 'is_staff']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    role = serializers.ChoiceField(choices=User.Role.choices)
    
    class Meta:
        model = User
        fields = ['email', 'username', 'password', 'password2', 'role', 'telephone', 'prenom', 'nom']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        
        # Validation automatique pour les patients
        if user.role == User.Role.PATIENT:
            user.est_valide = True
            user.save()
        
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        
        user = authenticate(username=email, password=password)
        
        if not user:
            raise serializers.ValidationError('Identifiants invalides')
        
        if not user.est_actif:
            raise serializers.ValidationError('Compte désactivé')
        
        # Génération des tokens JWT
        refresh = RefreshToken.for_user(user)
        
        return {
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }


class ProfilHandicapSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source='utilisateur.nom_complet', read_only=True)
    type_handicap_display = serializers.CharField(source='get_type_handicap_display', read_only=True)
    
    class Meta:
        model = ProfilHandicap
        fields = '__all__'
        read_only_fields = ['id', 'utilisateur', 'date_creation', 'date_modification']


class ProfilTherapeuteSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source='utilisateur.nom_complet', read_only=True)
    specialite_display = serializers.CharField(source='get_specialite_display', read_only=True)
    
    class Meta:
        model = ProfilTherapeute
        fields = '__all__'
        read_only_fields = ['id', 'utilisateur', 'date_creation', 'date_modification', 'est_valide', 'date_validation']


class ProfilProfessionnelSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source='utilisateur.nom_complet', read_only=True)
    
    class Meta:
        model = ProfilProfessionnel
        fields = '__all__'
        read_only_fields = ['id', 'utilisateur', 'date_creation', 'date_modification']


class PatientTherapeuteSerializer(serializers.ModelSerializer):
    patient_nom = serializers.CharField(source='patient.nom_complet', read_only=True)
    therapeute_nom = serializers.CharField(source='therapeute.nom_complet', read_only=True)
    frequence_suivi_display = serializers.CharField(source='get_frequence_suivi_display', read_only=True)
    
    class Meta:
        model = PatientTherapeute
        fields = '__all__'
        read_only_fields = ['id', 'date_creation']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Ancien mot de passe incorrect")
        return value
    
    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user