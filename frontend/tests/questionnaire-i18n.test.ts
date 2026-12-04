import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { workflowStatus } from '../src/app/core/workflow-status';

const languages = ['FR', 'EN'] as const;

for (const language of languages) {
    test('questionnaire translations and external consent keys exist: ' + language, () => {
        const file = new URL('../public/i18n/GardnAIze_data_' + language + '.json', import.meta.url);
        const data = JSON.parse(readFileSync(file, 'utf8'));
        assert.ok(data.aiNotice.title.trim());
        assert.ok(data.aiNotice.body.trim());
        for (const phase of ['PHOTO_MISSING', 'PHOTO_READY'] as const) {
            const key = workflowStatus(phase).messageKey.split('.')[1];
            assert.ok(data.workflowStatus[key].trim());
        }
        assert.notEqual(data.workflowStatus.photoMissing, data.workflowStatus.photoReady);
        assert.equal(typeof data.privacy.externalProcessingNotice, 'string');
        assert.equal(typeof data.privacy.consentTitle, 'string');
        assert.equal(typeof data.privacy.pending, 'string');
        assert.equal(typeof data.privacy.error, 'string');
        assert.ok(data.privacy.externalProcessingNotice.length > 200);
        assert.equal(typeof data.privacy.refuse, 'string');
        assert.equal(typeof data.privacy.acceptAndContinue, 'string');
        assert.equal(data.privacy.externalProcessingConsentKey, 'privacy.externalProcessingNotice');
        for (const question of ['exposure', 'soilType', 'waterAvailability',
                'maintenancePreference', 'evergreenPreferred', 'privacyScreeningRequired',
                'desiredHeight', 'matureSpread', 'rootSpace', 'preferredColors', 'budget', 'gardenStyle']) {
            assert.equal(typeof data.questionnaire[question].label, 'string');
            assert.ok(Object.keys(data.questionnaire[question].options).length > 0);
        }
        assert.deepEqual(Object.keys(data.questionnaire.matureSpread.options),
            ['UNDER_1M', 'FROM_1_TO_2M', 'FROM_2_TO_4M', 'OVER_4M', 'NO_PREFERENCE']);
        assert.deepEqual(Object.keys(data.questionnaire.rootSpace.options),
            ['VERY_LIMITED', 'LIMITED', 'MODERATE', 'UNRESTRICTED', 'UNKNOWN']);
    });
}
