import { Component, inject, signal } from '@angular/core';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { finalize, forkJoin, switchMap, timer, takeWhile, Subscription, take } from 'rxjs';
import { LoggerService } from './core/logger.service';
import {
    GardenApiService, Exposure, SoilType, RequirementLevel, PlantSuggestion, QuestionnaireCatalog, StagedPlantRecommendation
} from './core/garden-api.service';
import { isValidPhoto } from './core/photo-validation';
import { workflowStatus, type GardenWorkflowPhase } from './core/workflow-status';
import { canSubmitRecommendations, type ContextQuestion } from './core/context-question-state';

@Component({
    selector: 'app-root',
    standalone: true,
    imports: [
        MatToolbarModule, MatButtonModule, MatCardModule, MatCheckboxModule,
        MatFormFieldModule, MatInputModule, MatSelectModule
    ],
    templateUrl: './app.component.html',
    styleUrl: './app.component.scss'
})
export class AppComponent {
    private readonly logger = inject(LoggerService);
    private readonly gardenApi = inject(GardenApiService);

    readonly statusPhase = signal<GardenWorkflowPhase>('PHOTO_READY');
    readonly currentStatus = () => workflowStatus(this.statusPhase());

    readonly gardenName = signal('Mon jardin');
    readonly location = signal('');
    readonly countryCode = signal('FR');
    readonly climate = signal('UNKNOWN');
    readonly gardenDescription = signal('');
    readonly photoConfirmed = signal(false);
    readonly photoReady = signal(false);
    readonly validationLoading = signal(false);
    readonly photoValidated = signal(false);
    readonly questionnaire = signal<QuestionnaireCatalog | null>(null);
    readonly dictionary = signal<Record<string, unknown>>({});
    readonly language = signal<'FR' | 'EN'>('FR');
    readonly answers = signal<Record<string, string>>({});
    readonly consentVisible = signal(false);
    readonly consentAccepted = signal(false);
    readonly workflowLoading = signal(false);
    private selectedPhoto: File | null = null;
    private processingPoll?: Subscription;
    private contextPoll?: Subscription;
    readonly contextQuestion = signal<ContextQuestion | null>(null);
    readonly submittedAnswers = signal(false);
    readonly recommendations = signal<StagedPlantRecommendation[]>([]);
    readonly resultsState = signal<'WAITING' | 'READY' | 'EMPTY' | 'FAILED' | 'TIMEOUT'>('WAITING');
    private recommendationPoll?: Subscription;
    readonly trainingConsent = signal(false);
    private activeGardenId: string | null = null;
    private visionFinished = false;
    readonly processingRequestId = signal<string | null>(null);
    readonly exposure = signal<Exposure>('FULL_SUN');
    readonly soilType = signal<SoilType>('UNKNOWN');
    readonly waterAvailability = signal<RequirementLevel>('MODERATE');
    readonly maintenancePreference = signal<RequirementLevel>('LOW');
    readonly evergreenPreferred = signal(true);
    readonly privacyScreeningRequired = signal(false);
    readonly desiredHeightCm = signal<number | null>(null);
    readonly suggestions = signal<PlantSuggestion[]>([]);
    readonly loading = signal(false);
    readonly apiMessage = signal('Renseignez votre jardin et ses préférences.');
    readonly filename = signal('');
    readonly preview = signal('');
    readonly message = signal('Choisissez une photo pour commencer.');

    readonly countries = [
        { code: 'FR', label: 'France' },
        { code: 'BE', label: 'Belgique' },
        { code: 'CH', label: 'Suisse' },
        { code: 'ES', label: 'Espagne' },
        { code: 'IT', label: 'Italie' },
        { code: 'OTHER', label: 'Autre pays' }
    ];

    constructor() {
        this.changeLanguage('FR');
    }

    changeLanguage(language: 'FR' | 'EN'): void {
        this.language.set(language);
        this.gardenApi.loadDictionary(language).subscribe({
            next: dictionary => { if (this.language() === language) this.dictionary.set(dictionary); },
            error: () => this.message.set('Translations unavailable.')
        });
    }

    translate(key: string): string {
        const value = key.split('.').reduce<unknown>((node, part) => {
            if (node !== null && typeof node === 'object' && !Array.isArray(node)) {
                return (node as Record<string, unknown>)[part];
            }
            return undefined;
        }, this.dictionary());
        return typeof value === 'string' ? value : '';
    }

    setAnswer(key: string, value: string): void {
        this.answers.update(current => ({ ...current, [key]: value }));
        if (this.visionFinished && !this.allRequiredAnswered()) this.statusPhase.set('ANSWERS_REQUIRED');
    }

    allRequiredAnswered(): boolean {
        const catalog = this.questionnaire();
        return !!catalog && catalog.questions.every(q => !q.required || !!this.answers()[q.key]);
    }

    showConsent(): void {
        if (this.photoValidated() && !this.consentAccepted()) {
            this.consentVisible.set(true);
        }
    }

    refuseConsent(): void {
        this.resetPhotoWorkflow();
        this.statusPhase.set('CONSENT_REQUIRED');
        this.message.set(this.translate('privacy.refuse'));
    }

    acceptConsentAndSubmit(): void {
        const file = this.selectedPhoto;
        const catalog = this.questionnaire();
        if (!file || !catalog || !this.consentVisible()
                || this.workflowLoading()) {
            return;
        }
        this.consentAccepted.set(true);
        this.workflowLoading.set(true);
        this.statusPhase.set('VISION_RUNNING');
        this.message.set(this.translate('privacy.pending'));
        this.gardenApi.createGarden({
            name: this.gardenName().trim() || 'Mon jardin',
            location: this.location().trim(),
            countryCode: this.countryCode(),
            climateRegion: this.climate(),
            exposure: 'FULL_SUN' as Exposure,
            soilType: 'UNKNOWN' as SoilType
        }).pipe(
            switchMap(garden => this.gardenApi.startStagedPhoto(
                garden.id, file, this.gardenDescription().trim(),
                catalog.externalProcessingNoticeKey, this.trainingConsent()
            )),
            finalize(() => this.workflowLoading.set(false))
        ).subscribe({
            next: result => {
                this.processingRequestId.set(result.requestId);
                this.activeGardenId = result.gardenId;
                this.contextQuestion.set({ state: 'WAITING', questionKey: null, reason: null });
                this.statusPhase.set('VISION_RUNNING');
                this.startContextPolling(result.gardenId, result.requestId);
                this.message.set(this.language() === 'FR'
                    ? 'Nous avons bien reçu votre demande. Elle est enregistrée sous le numéro ' + result.requestId
                    : 'We have received your request. Your request number is ' + result.requestId);
                this.consentVisible.set(false);
                this.startProcessingPolling(result.gardenId, result.requestId);
            },
            error: () => {
                this.message.set(this.translate('privacy.error'));
                this.consentAccepted.set(false);
                this.statusPhase.set('FAILED');
            }
        });
    }

    contextCatalogQuestion() {
        const key = this.contextQuestion()?.questionKey;
        return key ? this.questionnaire()?.questions.find(q => q.key === key) : undefined;
    }

    standardQuestions() {
        const contextKey = this.contextQuestion()?.questionKey;
        return this.questionnaire()?.questions.filter(q => q.key !== contextKey) ?? [];
    }

    canSubmitStaged(): boolean {
        const context = this.contextQuestion();
        const answer = context?.questionKey ? this.answers()[context.questionKey] : undefined;
        return !!this.processingRequestId() && !this.submittedAnswers() && !this.workflowLoading()
            && canSubmitRecommendations(context, this.allRequiredAnswered(), answer);
    }

    submitStagedQuestionnaire(): void {
        const gardenId = this.activeGardenId;
        const requestId = this.processingRequestId();
        if (!gardenId || !requestId || !this.canSubmitStaged()) return;
        this.workflowLoading.set(true);
        this.statusPhase.set('ANSWERS_SUBMITTED');
        this.gardenApi.submitStagedAnswers(gardenId, requestId, this.answers())
            .pipe(finalize(() => this.workflowLoading.set(false)))
            .subscribe({
                next: () => {
                    this.submittedAnswers.set(true);
                    this.processingPoll?.unsubscribe();
                    this.contextPoll?.unsubscribe();
                    this.retryRecommendations();
                },
                error: () => this.statusPhase.set('FAILED')
            });
    }

    retryRecommendations(): void {
        const gardenId = this.activeGardenId;
        const requestId = this.processingRequestId();
        if (!gardenId || !requestId || !this.submittedAnswers()) return;
        this.recommendationPoll?.unsubscribe();
        this.resultsState.set('WAITING');
        this.statusPhase.set('PLANT_RUNNING');
        this.recommendationPoll = timer(0, 3000).pipe(
            take(100),
            switchMap(() => this.gardenApi.getStagedRecommendations(gardenId, requestId)),
            takeWhile(result => !['COMPLETED', 'FAILED', 'REJECTED', 'RECONCILIATION_REQUIRED'].includes(result.status), true)
        ).subscribe({
            next: result => {
                if (result.status === 'COMPLETED') {
                    this.recommendations.set(result.recommendations.slice(0, 5));
                    this.resultsState.set(this.recommendations().length ? 'READY' : 'EMPTY');
                    this.statusPhase.set('COMPLETED');
                } else if (['FAILED', 'REJECTED', 'RECONCILIATION_REQUIRED'].includes(result.status)) {
                    this.resultsState.set('FAILED');
                    this.statusPhase.set('FAILED');
                }
            },
            error: () => {
                this.resultsState.set('FAILED');
                this.statusPhase.set('FAILED');
            },
            complete: () => {
                if (this.resultsState() === 'WAITING') {
                    this.resultsState.set('TIMEOUT');
                    this.statusPhase.set('FAILED');
                }
            }
        });
    }

    private startContextPolling(gardenId: string, requestId: string): void {
        this.contextPoll?.unsubscribe();
        this.contextPoll = timer(1000, 3000).pipe(
            take(100),
            switchMap(() => this.gardenApi.getContextQuestion(gardenId, requestId)),
            takeWhile(context => context.state === 'WAITING', true)
        ).subscribe({
            next: context => {
                this.contextQuestion.set(context);
                if (context.state === 'READY') {
                    this.visionFinished = true;
                    this.statusPhase.set('CONTEXT_READY');
                } else if (context.state === 'SKIPPED') {
                    this.visionFinished = true;
                    this.statusPhase.set(this.allRequiredAnswered()
                        ? 'CONTEXT_READY' : 'ANSWERS_REQUIRED');
                } else if (context.state === 'UNAVAILABLE') {
                    this.statusPhase.set('FAILED');
                } else {
                    this.statusPhase.set('VISION_RUNNING');
                }
            },
            error: () => this.statusPhase.set('FAILED')
        });
    }

    private startProcessingPolling(gardenId: string, requestId: string): void {
        this.processingPoll?.unsubscribe();
        this.processingPoll = timer(2000, 3000).pipe(
            take(100),
            switchMap(() => this.gardenApi.getPhotoRequest(gardenId, requestId)),
            takeWhile(result => !['COMPLETED', 'FAILED', 'REJECTED', 'RECONCILIATION_REQUIRED'].includes(result.status), true)
        ).subscribe({
            next: result => {
                // Legacy worker currently completes after VISION, not PLANT.
                // Do not claim recommendations are ready before a PLANT result exists.
                if (result.status === 'COMPLETED') {
                    this.visionFinished = true;
                    if (this.contextQuestion()?.state === 'WAITING') this.statusPhase.set('QUESTIONNAIRE_RUNNING');
                }
                if (['FAILED', 'REJECTED', 'RECONCILIATION_REQUIRED'].includes(result.status)) this.statusPhase.set('FAILED');
                if (result.status === 'COMPLETED' || result.status === 'FAILED' || result.status === 'REJECTED' || result.status === 'RECONCILIATION_REQUIRED') {
                    this.message.set((this.language() === 'FR' ? 'Demande ' : 'Request ')
                        + requestId + ' : ' + result.status);
                }
            },
            error: () => this.message.set(this.language() === 'FR'
                ? 'Suivi temporairement indisponible. Conservez le numéro ' + requestId
                : 'Status temporarily unavailable. Keep request number ' + requestId)
        });
    }

    resetPhotoWorkflow(): void {
        this.recommendationPoll?.unsubscribe();
        this.recommendations.set([]);
        this.resultsState.set('WAITING');
        this.processingPoll?.unsubscribe();
        this.contextPoll?.unsubscribe();
        this.contextQuestion.set(null);
        this.submittedAnswers.set(false);
        this.activeGardenId = null;
        this.visionFinished = false;
        this.processingRequestId.set(null);
        this.statusPhase.set('PHOTO_READY');
        const oldPreview = this.preview();
        if (oldPreview) {
            URL.revokeObjectURL(oldPreview);
        }
        this.selectedPhoto = null;
        this.preview.set('');
        this.filename.set('');
        this.photoReady.set(false);
        this.photoConfirmed.set(false);
        this.photoValidated.set(false);
        this.questionnaire.set(null);
        this.answers.set({});
        this.consentVisible.set(false);
        this.consentAccepted.set(false);
        this.gardenDescription.set('');
        this.location.set('');
        this.climate.set('UNKNOWN');
    }

    canConfirmPhoto(): boolean {
        return this.photoReady() && this.location().trim().length > 0 &&
            this.countryCode().length > 0 && this.gardenDescription().length <= 1000;
    }

    confirmPhotoDetails(): void {
        if (!this.canConfirmPhoto()) {
            this.message.set('Ajoutez une photo, un pays et une ville ou un code postal.');
            return;
        }
        const file = this.selectedPhoto;
        if (!file || this.validationLoading()) {
            return;
        }
        this.photoConfirmed.set(true);
        this.validationLoading.set(true);
        this.statusPhase.set('VALIDATING');
        this.message.set('Validation GDAI-VALID en cours…');
        this.gardenApi.validatePhoto(file).pipe(
            switchMap(result => {
                if (!result.valid) {
                    throw new Error(result.reason || 'Photo non conforme');
                }
                return forkJoin({
                    catalog: this.gardenApi.getQuestionnaire(),
                    dictionary: this.gardenApi.loadDictionary(this.language())
                });
            }),
            finalize(() => this.validationLoading.set(false))
        ).subscribe({
            next: ({ catalog, dictionary }) => {
                this.photoValidated.set(true);
                this.statusPhase.set('CONSENT_REQUIRED');
                this.questionnaire.set(catalog);
                this.dictionary.set(dictionary);
                this.consentVisible.set(true);
                this.message.set('Photo validée. Acceptez le consentement externe pour lancer l’analyse.');
            },
            error: error => {
                this.photoConfirmed.set(false);
                this.photoValidated.set(false);
                this.statusPhase.set('FAILED');
                this.message.set(error instanceof Error ? error.message : 'Validation impossible');
            }
        });
    }

    editPhotoDetails(): void {
        this.photoConfirmed.set(false);
        this.photoValidated.set(false);
        this.questionnaire.set(null);
        this.answers.set({});
        this.consentVisible.set(false);
    }

    submitGarden(): void {
        if (!this.gardenName().trim() || !this.location().trim() || !this.countryCode() || this.loading()) {
            this.apiMessage.set('Renseignez le nom et la localisation.');
            return;
        }
        const height = this.desiredHeightCm();
        if (height !== null && (!Number.isInteger(height) || height < 20 || height > 3000)) {
            this.apiMessage.set('La hauteur souhaitée doit être comprise entre 20 et 3000 cm.');
            return;
        }
        this.loading.set(true);
        this.suggestions.set([]);
        this.gardenApi.createGarden({
            name: this.gardenName().trim(),
            location: this.location().trim(),
            countryCode: this.countryCode(),
            climateRegion: this.climate(),
            exposure: this.exposure(),
            soilType: this.soilType()
        }).pipe(
            switchMap(garden => this.gardenApi.savePreferences(garden.id, {
                waterAvailability: this.waterAvailability(),
                maintenancePreference: this.maintenancePreference(),
                evergreenPreferred: this.evergreenPreferred(),
                privacyScreeningRequired: this.privacyScreeningRequired(),
                desiredHeightCm: this.desiredHeightCm()
            }).pipe(switchMap(() => this.gardenApi.getRecommendations(garden.id)))),
            finalize(() => this.loading.set(false))
        ).subscribe({
            next: response => {
                this.suggestions.set(response.plants);
                this.apiMessage.set(
                    'Préférences enregistrées. Suggestions de démonstration : le moteur IA ne les utilise pas encore.'
                );
            },
            error: () => {
                this.apiMessage.set(
                    'Une étape a échoué (création, préférences ou recommandations). Réessayez après vérification du backend.'
                );
            }
        });
    }

    onFileSelected(event: Event): void {
        const input = event.target as HTMLInputElement;
        const file = input.files?.item(0);
        if (!file) {
            return;
        }
        if (!isValidPhoto(file.type, file.size)) {
            this.message.set('Format invalide ou fichier de plus de 5 Mio.');
            this.selectedPhoto = null;
            this.photoReady.set(false);
            this.photoConfirmed.set(false);
            input.value = '';
            this.logger.warn('Invalid photo');
            return;
        }
        const previous = this.preview();
        if (previous) {
            URL.revokeObjectURL(previous);
        }
        this.selectedPhoto = file;
        this.preview.set(URL.createObjectURL(file));
        this.photoReady.set(true);
        this.editPhotoDetails();
        this.filename.set(file.name);
        this.statusPhase.set('PHOTO_READY');
        this.message.set('Photo sélectionnée. Complétez la localisation puis confirmez.');
        this.logger.info('Photo selected');
    }
}
