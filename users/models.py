import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
from django.core.validators import MinLengthValidator, RegexValidator


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('L\'email est obligatoire')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'admin')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Le superutilisateur doit avoir is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Le superutilisateur doit avoir is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrateur'
        PATIENT = 'patient', 'Personne handicapée'
        THERAPEUTE = 'therapeute', 'Thérapeute'
        ENTREPRISE = 'entreprise', 'Entreprise'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, verbose_name='Adresse email')
    username = models.CharField(max_length=100, verbose_name='Nom d\'utilisateur')
    telephone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        validators=[
            RegexValidator(
                regex=r'^\+?[0-9\s\-\(\)]+$',
                message='Numéro de téléphone invalide'
            )
        ],
        verbose_name='Téléphone'
    )
    role = models.CharField(max_length=20, choices=Role.choices, verbose_name='Rôle')
    date_inscription = models.DateTimeField(default=timezone.now, verbose_name='Date d\'inscription')
    est_valide = models.BooleanField(default=False, verbose_name='Compte validé')
    est_actif = models.BooleanField(default=True, verbose_name='Compte actif')
    is_staff = models.BooleanField(default=False, verbose_name='Staff')
    
    # Champs communs
    prenom = models.CharField(max_length=100, blank=True, verbose_name='Prénom')
    nom = models.CharField(max_length=100, blank=True, verbose_name='Nom')
    date_naissance = models.DateField(null=True, blank=True, verbose_name='Date de naissance')
    adresse = models.TextField(blank=True, verbose_name='Adresse')
    ville = models.CharField(max_length=100, blank=True, verbose_name='Ville')
    pays = models.CharField(max_length=100, default='Bénin', verbose_name='Pays')
    photo_profil = models.ImageField(upload_to='profiles/', null=True, blank=True, verbose_name='Photo de profil')
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
        ]
    
    def __str__(self):
        return f"{self.username} ({self.email})"
    
    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}".strip() or self.username
    
    def get_role_display_fr(self):
        role_dict = dict(self.Role.choices)
        return role_dict.get(self.role, self.role)


class ProfilHandicap(models.Model):
    class TypeHandicap(models.TextChoices):
        MOTEUR = 'moteur', 'Handicap moteur'
        VISUEL = 'visuel', 'Handicap visuel'
        AUDITIF = 'auditif', 'Handicap auditif'
        MENTAL = 'mental', 'Handicap mental/intellectuel'
        PSYCHIQUE = 'psychique', 'Handicap psychique'
        MULTIPLE = 'multiple', 'Handicap multiple'
        AUTRE = 'autre', 'Autre handicap'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_handicap')
    type_handicap = models.CharField(max_length=20, choices=TypeHandicap.choices, verbose_name='Type de handicap')
    nom_handicap = models.CharField(max_length=100, verbose_name='Nom du handicap')
    date_diagnostic = models.DateField(null=True, blank=True, verbose_name='Date du diagnostic')
    
    # Champs JSON pour flexibilité
    besoins_adaptation = models.JSONField(default=list, verbose_name='Besoins d\'adaptation')
    capacites_autonomes = models.JSONField(default=list, verbose_name='Capacités autonomes')
    capacites_motrices = models.JSONField(default=list, verbose_name='Capacités motrices')
    condition_medicale = models.TextField(blank=True, verbose_name='Condition médicale')
    traitements = models.TextField(blank=True, verbose_name='Traitements en cours')
    commentaires = models.TextField(blank=True, verbose_name='Commentaires')
    
    # Niveau d'autonomie (1-10)
    niveau_autonomie = models.IntegerField(
        default=5,
        choices=[(i, f'Niveau {i}') for i in range(1, 11)],
        verbose_name='Niveau d\'autonomie'
    )
    
    # Documents
    certificat_medical = models.FileField(
        upload_to='certificats/',
        null=True,
        blank=True,
        verbose_name='Certificat médical'
    )
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Profil handicap'
        verbose_name_plural = 'Profils handicap'
    
    def __str__(self):
        return f"Profil handicap de {self.utilisateur.nom_complet}"


class ProfilTherapeute(models.Model):
    class Specialite(models.TextChoices):
        KINE = 'kinesitherapeute', 'Kinésithérapeute'
        ERGO = 'ergotherapeute', 'Ergothérapeute'
        PSY = 'psychomotricien', 'Psychomotricien'
        ORTHO = 'orthophoniste', 'Orthophoniste'
        MEDECIN = 'medecin_mpr', 'Médecin MPR'
        INFIRMIER = 'infirmier', 'Infirmier spécialisé'
        AUTRE = 'autre', 'Autre spécialité'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_therapeute')
    specialite = models.CharField(max_length=50, choices=Specialite.choices, verbose_name='Spécialité')
    numero_licence = models.CharField(max_length=50, unique=True, verbose_name='Numéro de licence/ordre')
    etablissement_attache = models.CharField(max_length=200, verbose_name='Établissement d\'attache')
    annees_experience = models.IntegerField(default=0, verbose_name='Années d\'expérience')
    
    # Champs JSON
    domaines_expertise = models.JSONField(default=list, verbose_name='Domaines d\'expertise')
    certifications = models.JSONField(default=list, verbose_name='Certifications')
    
    # Horaires et disponibilités
    heures_travail = models.JSONField(default=dict, verbose_name='Heures de travail')
    disponible_teleconsultation = models.BooleanField(default=False, verbose_name='Disponible pour téléconsultation')
    
    # Tarification
    tarif_consultation = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Tarif consultation (FCFA)'
    )
    
    # Validation
    pieces_justificatives = models.JSONField(default=list, verbose_name='Pièces justificatives')
    est_valide = models.BooleanField(default=False, verbose_name='Profil validé')
    date_validation = models.DateTimeField(null=True, blank=True, verbose_name='Date de validation')
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Profil thérapeute'
        verbose_name_plural = 'Profils thérapeutes'
    
    def __str__(self):
        return f"{self.utilisateur.nom_complet} - {self.get_specialite_display()}"


class ProfilProfessionnel(models.Model):
    class NiveauEtude(models.TextChoices):
        PRIMAIRE = 'primaire', 'Primaire'
        SECONDARE = 'secondaire', 'Secondaire'
        BAC = 'bac', 'Baccalauréat'
        BAC2 = 'bac+2', 'BAC+2 (BTS/DUT)'
        BAC3 = 'bac+3', 'BAC+3 (Licence)'
        BAC5 = 'bac+5', 'BAC+5 (Master)'
        DOCTORAT = 'doctorat', 'Doctorat'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_professionnel')
    
    # Informations professionnelles
    cv = models.FileField(upload_to='cvs/', null=True, blank=True, verbose_name='CV')
    lettre_motivation = models.TextField(blank=True, verbose_name='Lettre de motivation générique')
    
    # Champs JSON pour flexibilité
    competences = models.JSONField(default=list, verbose_name='Compétences')
    experiences = models.JSONField(default=list, verbose_name='Expériences professionnelles')
    formations = models.JSONField(default=list, verbose_name='Formations')
    certifications = models.JSONField(default=list, verbose_name='Certifications professionnelles')
    langues = models.JSONField(default=list, verbose_name='Langues parlées')
    
    # Niveau d'autonomie professionnelle (1-10)
    niveau_autonomie_pro = models.IntegerField(
        default=5,
        choices=[(i, f'Niveau {i}') for i in range(1, 11)],
        verbose_name='Niveau d\'autonomie professionnelle'
    )
    
    # Préférences
    preferences_travail = models.JSONField(default=dict, verbose_name='Préférences de travail')
    type_contrat_prefere = models.CharField(
        max_length=50,
        choices=[
            ('cdi', 'CDI'),
            ('cdd', 'CDD'),
            ('interim', 'Intérim'),
            ('freelance', 'Freelance'),
            ('stage', 'Stage'),
            ('alternance', 'Alternance'),
        ],
        default='cdi',
        verbose_name='Type de contrat préféré'
    )
    
    # Mobilité
    mobilite_geographique = models.BooleanField(default=False, verbose_name='Mobilité géographique')
    zones_mobilite = models.JSONField(default=list, verbose_name='Zones de mobilité')
    permis_conduire = models.BooleanField(default=False, verbose_name='Permis de conduire')
    
    # Statut recherche
    en_recherche = models.BooleanField(default=True, verbose_name='En recherche active')
    date_disponibilite = models.DateField(null=True, blank=True, verbose_name='Date de disponibilité')
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Profil professionnel'
        verbose_name_plural = 'Profils professionnels'
    
    def __str__(self):
        return f"Profil professionnel de {self.utilisateur.nom_complet}"


class PatientTherapeute(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='therapeutes')
    therapeute = models.ForeignKey(User, on_delete=models.CASCADE, related_name='patients')
    date_debut = models.DateTimeField(auto_now_add=True, verbose_name='Date de début')
    date_fin = models.DateTimeField(null=True, blank=True, verbose_name='Date de fin')
    est_actif = models.BooleanField(default=True, verbose_name='Relation active')
    
    # Informations de suivi
    objectifs = models.TextField(blank=True, verbose_name='Objectifs thérapeutiques')
    frequence_suivi = models.CharField(
        max_length=50,
        default='hebdomadaire',
        choices=[
            ('quotidien', 'Quotidien'),
            ('hebdomadaire', 'Hebdomadaire'),
            ('bimensuel', 'Bimensuel'),
            ('mensuel', 'Mensuel'),
        ],
        verbose_name='Fréquence de suivi'
    )
    
    commentaires = models.TextField(blank=True, verbose_name='Commentaires')
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Relation patient-thérapeute'
        verbose_name_plural = 'Relations patients-thérapeutes'
        unique_together = ['patient', 'therapeute']
        indexes = [
            models.Index(fields=['patient', 'therapeute']),
            models.Index(fields=['est_actif']),
        ]
    
    def __str__(self):
        return f"{self.patient.nom_complet} → {self.therapeute.nom_complet}"