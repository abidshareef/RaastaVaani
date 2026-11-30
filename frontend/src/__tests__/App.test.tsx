import { describe, expect, it } from 'vitest';
import { UI_STRINGS } from '../services/i18n';

describe('RaastaVaani Frontend Localization & Safety Copy', () => {
  it('provides complete English, Hindi, and Telugu translations and demo samples', () => {
    for (const lang of ['en', 'hi', 'te'] as const) {
      expect(UI_STRINGS[lang].startConversation.length).toBeGreaterThan(5);
      expect(UI_STRINGS[lang].demoSamples.length).toBe(3);
      expect(UI_STRINGS[lang].simWarning).toContain('GSTN');
    }
  });
});
