import uuid
from django.db import models
from django.utils import timezone
from users.models import User


class ProgrammeReeducation(models.Model):
    class NiveauDifficulte(models.TextChoices):
        DEBUTANT = 'debutant', 'Débutant'
        INTERMEDIAIRE = 'intermediaire', 'Intermédiaire'
        AVANCE = 'avance', 'Avancé'
        EXPERT = 'expert', 'Expert'
    
    class StatutProgramme(models.TextChoices):
        BROUILLON = 'brouillon', 'Brouillon'
        ACTIF = 'actif', 'Actif'
        ARCHIVE = 'archive', 'Archivé'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    createur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='programmes_crees')
    titre = models.CharField(max_length=200, verbose_name='Titre du programme')
    description = models.TextField(verbose_name='Description')
    objectifs = models.TextField(verbose_name='Objectifs')
    
    # Caractéristiques
    duree_estimee_semaines = models.IntegerField(default=4, verbose_name='Durée estimée (semaines)')
    niveau_difficulte = models.CharField(
        max_length=20,
        choices=NiveauDifficulte.choices,
        default=NiveauDifficulte.DEBUTANT,
        verbose_name='Niveau de difficulté'
    )
    
    # Ciblage
    handicaps_cibles = models.JSONField(default=list, verbose_name='Handicaps cibles')
    categories_cibles = models.JSONField(default=list, verbose_name='Catégories cibles')
    
    # Informations complémentaires
    resultats_attendus = models.TextField(verbose_name='Résultats attendus')
    prerequis = models.TextField(blank=True, verbose_name='Prérequis')
    materiel_necessaire = models.JSONField(default=list, verbose_name='Matériel nécessaire')
    precautions = models.TextField(blank=True, verbose_name='Précautions')
    
    # Métadonnées
    statut = models.CharField(
        max_length=20,
        choices=StatutProgramme.choices,
        default=StatutProgramme.BROUILLON,
        verbose_name='Statut'
    )
    est_public = models.BooleanField(default=False, verbose_name='Programme public')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    # Statistiques
    nombre_vues = models.IntegerField(default=0, verbose_name='Nombre de vues')
    nombre_attributions = models.IntegerField(default=0, verbose_name='Nombre d\'attributions')
    
    class Meta:
        verbose_name = 'Programme de rééducation'
        verbose_name_plural = 'Programmes de rééducation'
        indexes = [
            models.Index(fields=['createur']),
            models.Index(fields=['statut']),
            models.Index(fields=['niveau_difficulte']),
        ]
    
    def __str__(self):
        return self.titre
    
    def increment_vues(self):
        self.nombre_vues += 1
        self.save(update_fields=['nombre_vues'])
    
    def increment_attributions(self):
        self.nombre_attributions += 1
        self.save(update_fields=['nombre_attributions'])


class Exercice(models.Model):
    class TypeExercice(models.TextChoices):
        MOBILITE = 'mobilite', 'Mobilité'
        FORCE = 'force', 'Force'
        EQUILIBRE = 'equilibre', 'Équilibre'
        COORDINATION = 'coordination', 'Coordination'
        ETIREMENT = 'etirement', 'Étirement'
        RESPIRATION = 'respiration', 'Respiration'
        COGNITIF = 'cognitif', 'Exercice cognitif'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    programme = models.ForeignKey(
        ProgrammeReeducation,
        on_delete=models.CASCADE,
        related_name='exercices',
        null=True,
        blank=True
    )
    createur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exercices_crees')
    
    titre = models.CharField(max_length=200, verbose_name='Titre de l\'exercice')
    description = models.TextField(verbose_name='Description')
    instructions = models.TextField(verbose_name='Instructions détaillées')
    
    # Caractéristiques
    type_exercice = models.CharField(max_length=20, choices=TypeExercice.choices, verbose_name='Type d\'exercice')
    duree_estimee_minutes = models.IntegerField(default=10, verbose_name='Durée estimée (minutes)')
    frequence_recommandee = models.CharField(
        max_length=100,
        default='quotidien',
        choices=[
            ('quotidien', 'Quotidien'),
            ('tous_2_jours', 'Tous les 2 jours'),
            ('hebdomadaire', 'Hebdomadaire'),
            ('bimensuel', 'Bimensuel'),
        ],
        verbose_name='Fréquence recommandée'
    )
    
    # Médias
    url_video = models.URLField(max_length=500, blank=True, verbose_name='URL vidéo')
    video_file = models.FileField(
        upload_to='exercices/videos/',
        null=True,
        blank=True,
        verbose_name='Fichier vidéo'
    )
    images = models.JSONField(default=list, verbose_name='Images démonstratives')
    
    # Organisation
    ordre_dans_programme = models.IntegerField(default=0, verbose_name='Ordre dans le programme')
    materiel_requis = models.JSONField(default=list, verbose_name='Matériel requis')
    precautions = models.TextField(blank=True, verbose_name='Précautions spécifiques')
    
    # Adaptations
    variantes_adaptees = models.JSONField(default=list, verbose_name='Variantes adaptées')
    niveaux_difficulte = models.JSONField(default=list, verbose_name='Niveaux de difficulté disponibles')
    
    # Métadonnées
    est_valide = models.BooleanField(default=False, verbose_name='Exercice validé')
    est_public = models.BooleanField(default=False, verbose_name='Exercice public')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    # Statistiques
    nombre_vues = models.IntegerField(default=0, verbose_name='Nombre de vues')
    nombre_realisations = models.IntegerField(default=0, verbose_name='Nombre de réalisations')
    
    class Meta:
        verbose_name = 'Exercice'
        verbose_name_plural = 'Exercices'
        ordering = ['ordre_dans_programme']
        indexes = [
            models.Index(fields=['programme']),
            models.Index(fields=['createur']),
            models.Index(fields=['type_exercice']),
        ]
    
    def __str__(self):
        return self.titre
    
    def increment_vues(self):
        self.nombre_vues += 1
        self.save(update_fields=['nombre_vues'])
    
    def increment_realisations(self):
        self.nombre_realisations += 1
        self.save(update_fields=['nombre_realisations'])


class AttributionProgramme(models.Model):
    class StatutAttribution(models.TextChoices):
        EN_COURS = 'en_cours', 'En cours'
        TERMINE = 'termine', 'Terminé'
        ABANDON = 'abandon', 'Abandonné'
        SUSPENDU = 'suspendu', 'Suspendu'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='programmes_attribues')
    programme = models.ForeignKey(ProgrammeReeducation, on_delete=models.CASCADE, related_name='attributions')
    therapeute = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attributions_prescrites')
    
    # Dates
    date_attribution = models.DateTimeField(auto_now_add=True, verbose_name='Date d\'attribution')
    date_debut = models.DateTimeField(default=timezone.now, verbose_name='Date de début')
    date_fin_prevue = models.DateTimeField(null=True, blank=True, verbose_name='Date de fin prévue')
    date_fin_reelle = models.DateTimeField(null=True, blank=True, verbose_name='Date de fin réelle')
    
    # Paramètres
    statut = models.CharField(
        max_length=20,
        choices=StatutAttribution.choices,
        default=StatutAttribution.EN_COURS,
        verbose_name='Statut'
    )
    objectifs_personnalises = models.TextField(blank=True, verbose_name='Objectifs personnalisés')
    frequence_recommandee = models.CharField(
        max_length=50,
        default='hebdomadaire',
        verbose_name='Fréquence recommandée'
    )
    
    # Suivi
    progression = models.FloatField(default=0.0, verbose_name='Progression (%)')
    derniere_seance = models.DateTimeField(null=True, blank=True, verbose_name='Dernière séance')
    prochaine_seance = models.DateTimeField(null=True, blank=True, verbose_name='Prochaine séance prévue')
    
    # Notes
    notes_therapeute = models.TextField(blank=True, verbose_name='Notes du thérapeute')
    notes_patient = models.TextField(blank=True, verbose_name='Notes du patient')
    
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Attribution de programme'
        verbose_name_plural = 'Attributions de programmes'
        unique_together = ['patient', 'programme', 'therapeute']
        indexes = [
            models.Index(fields=['patient', 'statut']),
            models.Index(fields=['therapeute']),
            models.Index(fields=['statut']),
            models.Index(fields=['progression']),
        ]
    
    def __str__(self):
        return f"{self.patient.nom_complet} - {self.programme.titre}"
    
    def update_progression(self):
        # Calcul de la progression basée sur les exercices réalisés
        total_exercices = self.programme.exercices.count()
        if total_exercices == 0:
            self.progression = 0
        else:
            realisations = RealisationExercice.objects.filter(
                attribution=self,
                est_complete=True
            ).count()
            self.progression = (realisations / total_exercices) * 100
        self.save(update_fields=['progression'])


class RealisationExercice(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exercice = models.ForeignKey(Exercice, on_delete=models.CASCADE, related_name='realisations')
    attribution = models.ForeignKey(AttributionProgramme, on_delete=models.CASCADE, related_name='realisations')
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='realisations_exercices')
    
    # Dates
    date_realisation = models.DateTimeField(default=timezone.now, verbose_name='Date de réalisation')
    date_saisie = models.DateTimeField(auto_now_add=True, verbose_name='Date de saisie')
    
    # Évaluation
    niveau_douleur = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, f'Niveau {i}') for i in range(0, 11)],
        verbose_name='Niveau de douleur (0-10)'
    )
    niveau_difficulte = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, f'Niveau {i}') for i in range(0, 11)],
        verbose_name='Niveau de difficulté perçu (0-10)'
    )
    duree_minutes = models.IntegerField(null=True, blank=True, verbose_name='Durée réelle (minutes)')
    repetitions = models.IntegerField(null=True, blank=True, verbose_name='Nombre de répétitions')
    
    # Feedback
    commentaires_patient = models.TextField(blank=True, verbose_name='Commentaires du patient')
    observations = models.TextField(blank=True, verbose_name='Observations')
    
    # Validation
    est_complete = models.BooleanField(default=False, verbose_name='Exercice complété')
    est_valide = models.BooleanField(default=False, verbose_name='Réalisation validée par thérapeute')
    
    # Métriques
    qualite_execution = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, f'Niveau {i}') for i in range(1, 6)],
        verbose_name='Qualité d\'exécution (1-5)'
    )
    effort_percu = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, f'Niveau {i}') for i in range(1, 6)],
        verbose_name='Effort perçu (1-5)'
    )
    
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Réalisation d\'exercice'
        verbose_name_plural = 'Réalisations d\'exercices'
        indexes = [
            models.Index(fields=['patient', 'date_realisation']),
            models.Index(fields=['exercice']),
            models.Index(fields=['attribution']),
            models.Index(fields=['est_complete']),
        ]
    
    def __str__(self):
        return f"{self.patient.nom_complet} - {self.exercice.titre}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if self.est_complete and not is_new:
            # Mettre à jour la progression de l'attribution
            self.attribution.update_progression()
            
            # Mettre à jour les statistiques de l'exercice
            self.exercice.increment_realisations()