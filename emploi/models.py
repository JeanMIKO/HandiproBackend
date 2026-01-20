import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator
from users.models import User
from users.models import ProfilHandicap


class PointEntreprise(models.Model):
    class SecteurActivite(models.TextChoices):
        TECHNOLOGIE = 'technologie', 'Technologie'
        SANTE = 'sante', 'Santé'
        EDUCATION = 'education', 'Éducation'
        FINANCE = 'finance', 'Finance'
        COMMERCE = 'commerce', 'Commerce'
        INDUSTRIE = 'industrie', 'Industrie'
        TRANSPORT = 'transport', 'Transport'
        TOURISME = 'tourisme', 'Tourisme'
        AGRICULTURE = 'agriculture', 'Agriculture'
        AUTRE = 'autre', 'Autre'
    
    class TailleEntreprise(models.TextChoices):
        MICRO = 'micro', 'Micro-entreprise (1-9)'
        PETITE = 'petite', 'Petite entreprise (10-49)'
        MOYENNE = 'moyenne', 'Moyenne entreprise (50-249)'
        GRANDE = 'grande', 'Grande entreprise (250+)'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='entreprise')
    
    # Informations entreprise
    nom_entreprise = models.CharField(max_length=200, verbose_name='Nom de l\'entreprise')
    secteur_activite = models.CharField(
        max_length=50,
        choices=SecteurActivite.choices,
        verbose_name='Secteur d\'activité'
    )
    taille_entreprise = models.CharField(
        max_length=20,
        choices=TailleEntreprise.choices,
        verbose_name='Taille de l\'entreprise'
    )
    description = models.TextField(blank=True, verbose_name='Description de l\'entreprise')
    
    # Localisation
    localisation_siege = models.CharField(max_length=200, verbose_name='Localisation du siège')
    regions_operation = models.JSONField(default=list, verbose_name='Régions d\'opération')
    
    # Contact
    contact_rh = models.CharField(max_length=200, verbose_name='Contact RH')
    email_contact = models.EmailField(verbose_name='Email de contact')
    telephone_contact = models.CharField(max_length=20, verbose_name='Téléphone de contact')
    site_web = models.URLField(blank=True, verbose_name='Site web')
    
    # Score d'inclusivité
    score_inclusivite = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Score d\'inclusivité (0-100)'
    )
    nb_embauches_ph = models.IntegerField(default=0, verbose_name='Nombre d\'embauches PH')
    
    # Politiques d'inclusion
    politiques_inclusion = models.JSONField(default=list, verbose_name='Politiques d\'inclusion')
    amenagements_disponibles = models.JSONField(default=list, verbose_name='Aménagements disponibles')
    partenariats = models.JSONField(default=list, verbose_name='Partenariats')
    
    # Validation
    est_valide = models.BooleanField(default=False, verbose_name='Entreprise validée')
    date_validation = models.DateTimeField(null=True, blank=True, verbose_name='Date de validation')
    
    # Métadonnées
    logo = models.ImageField(upload_to='entreprises/logos/', null=True, blank=True, verbose_name='Logo')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Point entreprise'
        verbose_name_plural = 'Points entreprises'
    
    def __str__(self):
        return self.nom_entreprise
    
    def update_score_inclusivite(self):
        """Met à jour le score d'inclusivité basé sur divers facteurs"""
        score = 0
        
        # Points pour les aménagements disponibles
        score += len(self.amenagements_disponibles) * 5
        
        # Points pour les politiques d'inclusion
        score += len(self.politiques_inclusion) * 10
        
        # Points pour les embauches
        score += min(self.nb_embauches_ph * 15, 40)
        
        self.score_inclusivite = min(score, 100)
        self.save(update_fields=['score_inclusivite'])


class OffreEmploi(models.Model):
    class TypeContrat(models.TextChoices):
        CDI = 'cdi', 'CDI'
        CDD = 'cdd', 'CDD'
        INTERIM = 'interim', 'Intérim'
        FREELANCE = 'freelance', 'Freelance'
        STAGE = 'stage', 'Stage'
        ALTERNANCE = 'alternance', 'Alternance'
        APPRENTISSAGE = 'apprentissage', 'Apprentissage'
    
    class NiveauAdaptation(models.TextChoices):
        FAIBLE = 'faible', 'Faible (peu d\'adaptation nécessaire)'
        MOYEN = 'moyen', 'Moyen (adaptations modérées)'
        ELEVE = 'eleve', 'Élevé (adaptations importantes)'
        TRES_ELEVE = 'tres_eleve', 'Très élevé (poste spécialement adapté)'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entreprise = models.ForeignKey(PointEntreprise, on_delete=models.CASCADE, related_name='offres')
    
    # Informations poste
    titre_poste = models.CharField(max_length=200, verbose_name='Titre du poste')
    description = models.TextField(verbose_name='Description du poste')
    responsabilites = models.TextField(verbose_name='Responsabilités')
    
    # Localisation
    localisation = models.CharField(max_length=200, verbose_name='Localisation')
    tele_travail_possible = models.BooleanField(default=False, verbose_name='Télétravail possible')
    pourcentage_teletravail = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='Pourcentage télétravail'
    )
    
    # Conditions
    type_contrat = models.CharField(
        max_length=20,
        choices=TypeContrat.choices,
        verbose_name='Type de contrat'
    )
    salaire_estime = models.CharField(max_length=100, blank=True, verbose_name='Salaire estimé')
    avantages = models.JSONField(default=list, verbose_name='Avantages')
    
    # Niveau d'adaptation (Obligatoire selon spécifications)
    niveau_adaptation = models.CharField(
        max_length=20,
        choices=NiveauAdaptation.choices,
        verbose_name='Niveau d\'adaptation nécessaire'
    )
    
    # Compétences
    competences_requises = models.JSONField(default=list, verbose_name='Compétences requises')
    competences_souhaitees = models.JSONField(default=list, verbose_name='Compétences souhaitées')
    niveau_etude = models.CharField(max_length=100, blank=True, verbose_name='Niveau d\'étude')
    experience_requise = models.CharField(max_length=100, blank=True, verbose_name='Expérience requise')
    
    # Dates
    date_publication = models.DateTimeField(default=timezone.now, verbose_name='Date de publication')
    date_limite = models.DateTimeField(null=True, blank=True, verbose_name='Date limite')
    date_debut = models.DateField(null=True, blank=True, verbose_name='Date de début')
    
    # Statut
    est_valide = models.BooleanField(default=False, verbose_name='Offre validée')
    est_active = models.BooleanField(default=True, verbose_name='Offre active')
    
    # Métadonnées
    nombre_vues = models.IntegerField(default=0, verbose_name='Nombre de vues')
    nombre_candidatures = models.IntegerField(default=0, verbose_name='Nombre de candidatures')
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Offre d\'emploi'
        verbose_name_plural = 'Offres d\'emploi'
        indexes = [
            models.Index(fields=['entreprise']),
            models.Index(fields=['est_active', 'est_valide']),
            models.Index(fields=['type_contrat']),
            models.Index(fields=['niveau_adaptation']),
            models.Index(fields=['date_publication']),
        ]
    
    def __str__(self):
        return f"{self.titre_poste} - {self.entreprise.nom_entreprise}"
    
    def increment_vues(self):
        self.nombre_vues += 1
        self.save(update_fields=['nombre_vues'])
    
    def increment_candidatures(self):
        self.nombre_candidatures += 1
        self.save(update_fields=['nombre_candidatures'])
    
    def est_expiree(self):
        if self.date_limite:
            return timezone.now() > self.date_limite
        return False
    
    @property
    def jours_restants(self):
        if self.date_limite:
            delta = self.date_limite - timezone.now()
            return max(0, delta.days)
        return None


class AmenagementPoste(models.Model):
    class CategorieAmenagement(models.TextChoices):
        ACCESSIBILITE = 'accessibilite', 'Accessibilité'
        EQUIPEMENT = 'equipement', 'Équipement'
        LOGICIEL = 'logiciel', 'Logiciel'
        ORGANISATION = 'organisation', 'Organisation du travail'
        FORMATION = 'formation', 'Formation'
        AUTRE = 'autre', 'Autre'
    
    class StatutDisponibilite(models.TextChoices):
        DISPONIBLE = 'disponible', 'Disponible'
        A_PREVOIR = 'a_prevoir', 'À prévoir'
        EN_COURS = 'en_cours', 'En cours d\'acquisition'
        NON_DISPONIBLE = 'non_disponible', 'Non disponible'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    offre = models.ForeignKey(OffreEmploi, on_delete=models.CASCADE, related_name='amenagements')
    
    categorie = models.CharField(
        max_length=50,
        choices=CategorieAmenagement.choices,
        verbose_name='Catégorie d\'aménagement'
    )
    type_amenagement = models.CharField(max_length=100, verbose_name='Type d\'aménagement')
    description = models.TextField(verbose_name='Description')
    
    delai_mise_en_oeuvre = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Délai de mise en œuvre'
    )
    statut_disponibilite = models.CharField(
        max_length=20,
        choices=StatutDisponibilite.choices,
        default=StatutDisponibilite.DISPONIBLE,
        verbose_name='Statut de disponibilité'
    )
    
    cout_estime = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Coût estimé (FCFA)'
    )
    
    # Informations complémentaires
    fournisseur = models.CharField(max_length=200, blank=True, verbose_name='Fournisseur')
    contact_fournisseur = models.CharField(max_length=200, blank=True, verbose_name='Contact fournisseur')
    garantie = models.CharField(max_length=100, blank=True, verbose_name='Garantie')
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Aménagement de poste'
        verbose_name_plural = 'Aménagements de poste'
    
    def __str__(self):
        return f"{self.type_amenagement} - {self.offre.titre_poste}"


class Candidature(models.Model):
    class StatutCandidature(models.TextChoices):
        SOUMISE = 'soumise', 'Soumise'
        EXAMINEE = 'examinee', 'Examinée'
        ENTRETIEN = 'entretien', 'Convocation entretien'
        ACCEPTEE = 'acceptee', 'Acceptée'
        REFUSEE = 'refusee', 'Refusée'
        RETIREE = 'retiree', 'Retirée'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    professionnel = models.ForeignKey(User, on_delete=models.CASCADE, related_name='candidatures')
    offre = models.ForeignKey(OffreEmploi, on_delete=models.CASCADE, related_name='candidatures')
    
    # Informations candidature
    date_candidature = models.DateTimeField(default=timezone.now, verbose_name='Date de candidature')
    lettre_motivation = models.TextField(verbose_name='Lettre de motivation')
    
    # Documents
    cv_joint = models.FileField(
        upload_to='candidatures/cvs/',
        null=True,
        blank=True,
        verbose_name='CV joint'
    )
    autres_documents = models.JSONField(default=list, verbose_name='Autres documents')
    
    # Évaluation
    statut = models.CharField(
        max_length=20,
        choices=StatutCandidature.choices,
        default=StatutCandidature.SOUMISE,
        verbose_name='Statut'
    )
    score_matching = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name='Score de matching (0-100)'
    )
    
    # Feedback
    feedback_recruteur = models.TextField(blank=True, verbose_name='Feedback du recruteur')
    date_feedback = models.DateTimeField(null=True, blank=True, verbose_name='Date du feedback')
    
    # Notes internes
    notes_recruteur = models.TextField(blank=True, verbose_name='Notes du recruteur')
    
    # Dates importantes
    date_examen = models.DateTimeField(null=True, blank=True, verbose_name='Date d\'examen')
    date_entretien = models.DateTimeField(null=True, blank=True, verbose_name='Date d\'entretien')
    date_decision = models.DateTimeField(null=True, blank=True, verbose_name='Date de décision')
    
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Candidature'
        verbose_name_plural = 'Candidatures'
        unique_together = ['professionnel', 'offre']
        indexes = [
            models.Index(fields=['professionnel']),
            models.Index(fields=['offre']),
            models.Index(fields=['statut']),
            models.Index(fields=['date_candidature']),
            models.Index(fields=['score_matching']),
        ]
    
    def __str__(self):
        return f"{self.professionnel.nom_complet} - {self.offre.titre_poste}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            # Incrémenter le compteur de candidatures de l'offre
            self.offre.increment_candidatures()
            
            # Calculer le score de matching
            self.calculer_score_matching()
    
    def calculer_score_matching(self):
        """Calcule le score de matching entre le candidat et l'offre"""
        score = 0
        
        try:
            profil_pro = self.professionnel.profil_professionnel
            offre = self.offre
            
            # 1. Compétences (40 points max)
            competences_candidat = set(profil_pro.competences or [])
            competences_requises = set(offre.competences_requises or [])
            
            if competences_requises:
                correspondance = len(competences_candidat.intersection(competences_requises))
                score += (correspondance / len(competences_requises)) * 40
            
            # 2. Type de contrat (10 points)
            if profil_pro.type_contrat_prefere == offre.type_contrat:
                score += 10
            
            # 3. Localisation (15 points)
            if profil_pro.mobilite_geographique or offre.tele_travail_possible:
                score += 15
            
            # 4. Niveau d'adaptation (20 points)
            # Vérifier compatibilité avec le profil handicap
            try:
                profil_handicap = self.professionnel.profil_handicap
                niveau_adaptation_offre = offre.niveau_adaptation
                
                # Logique simplifiée de compatibilité
                if niveau_adaptation_offre in ['eleve', 'tres_eleve']:
                    score += 20
                elif niveau_adaptation_offre == 'moyen':
                    score += 15
                elif niveau_adaptation_offre == 'faible':
                    score += 10
            except ProfilHandicap.DoesNotExist:
                pass
            
            # 5. Expérience (15 points)
            # Simplification : on donne des points si le candidat a des expériences
            if profil_pro.experiences and len(profil_pro.experiences) > 0:
                score += min(len(profil_pro.experiences) * 3, 15)
            
            # Assurer que le score est entre 0 et 100
            self.score_matching = min(round(score), 100)
            self.save(update_fields=['score_matching'])
            
        except Exception as e:
            # En cas d'erreur, on ne met pas à jour le score
            pass