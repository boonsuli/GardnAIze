import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const languages = ['FR', 'EN'] as const;

for (const language of languages) {
    test('questionnaire translations and external consent keys exist: ' + language, () => {
        const file = new URL('../public/i18n/GardnAIze_data_' + language + '.json', import.meta.url);
        const data = JSON.parse(readFileSync(file, 'utf8'));
        assert.equal(typeof data.privacy.externalProcessingNotice, 'string');
        for (const key of ['title', 'photo', 'WAITING', 'READY', 'EMPTY', 'FAILED', 'TIMEOUT', 'retry', 'noReasons', 'answers', 'newGarden']) {
            assert.ok(typeof data.results[key] === 'string' && data.results[key].trim().length > 0, key);
        }
        for (const code of ['SUN_EXPOSURE_MATCH', 'SOIL_DRAINAGE_MATCH', 'SOIL_TYPE_MATCH',
                'PLANTING_CONTEXT_MATCH', 'HARDINESS_MATCH', 'HARDINESS_CAUTION',
                'WATER_MATCH', 'WATER_CAUTION', 'MAINTENANCE_MATCH', 'MAINTENANCE_CAUTION',
                'HEIGHT_MATCH', 'HEIGHT_CAUTION', 'SPREAD_MATCH', 'SPREAD_CAUTION',
                'EVERGREEN_MATCH', 'EVERGREEN_CAUTION']) {
            assert.ok(typeof data.results.reasons[code] === 'string' && data.results.reasons[code].trim(), code);
        }
        for (const key of ['imageUnavailable', 'imageSource', 'imageLicense', 'unknownReason', 'compatibility', 'caution']) {
            assert.ok(typeof data.results[key] === 'string' && data.results[key].trim(), key);
        }
        assert.ok(data.aiNotice.title.trim().length > 0);
        assert.ok(data.aiNotice.body.trim().length > 0);
        assert.match(data.privacy.externalProcessingNotice, language === 'FR' ? /actuellement conservée/ : /currently retained/);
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
