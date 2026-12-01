// ─── DOM references ──────────────────────────────────────────────────────────
const sourceLanguage = document.querySelector('#source-language');
const targetLanguage = document.querySelector('#target-language');
const sourceText = document.querySelector('#source-text');
const translatedText = document.querySelector('#translated-text');
const translateButton = document.querySelector('#translate-button');
const swapButton = document.querySelector('#swap-button');
const clearButton = document.querySelector('#clear-button');
const copyButton = document.querySelector('#copy-button');
const characterCount = document.querySelector('#character-count');
const sourceLanguageName = document.querySelector('#source-language-name');
const targetLanguageName = document.querySelector('#target-language-name');
const translationStatus = document.querySelector('#translation-status');
const errorMessage = document.querySelector('#error-message');
const speakSourceButton = document.querySelector('#speak-source-button');
const speakTranslationButton = document.querySelector('#speak-translation-button');

let serverLanguages = null;
let hasSupportedTargets = true;

// ─── Language helpers ─────────────────────────────────────────────────────────
function updateLanguageNames() {
  sourceLanguageName.textContent = sourceLanguage.selectedOptions[0].textContent;
  targetLanguageName.textContent = targetLanguage.selectedOptions[0].textContent;
}

function updateCharacterCount() {
  characterCount.textContent = `${sourceText.value.length} / 5000`;
}

function makeLanguageOption(language) {
  const option = document.createElement('option');
  option.value = language.code;
  option.textContent = language.name;
  return option;
}

function updateTargetOptions(preferredTarget = targetLanguage.value) {
  if (!serverLanguages) return;

  const source = serverLanguages.find((l) => l.code === sourceLanguage.value);
  const supportedTargets = source
    ? serverLanguages.filter((l) => source.targets.includes(l.code) && l.code !== source.code)
    : [];

  targetLanguage.replaceChildren(...supportedTargets.map(makeLanguageOption));
  hasSupportedTargets = supportedTargets.length > 0;
  targetLanguage.disabled = !hasSupportedTargets;

  if (!hasSupportedTargets) {
    const option = document.createElement('option');
    option.textContent = 'No supported target languages';
    option.value = '';
    targetLanguage.append(option);
    return;
  }

  const fallbackTarget = supportedTargets.find((l) => l.code === 'es')?.code
    || supportedTargets[0].code;
  targetLanguage.value = supportedTargets.some((l) => l.code === preferredTarget)
    ? preferredTarget
    : fallbackTarget;
}

async function loadServerLanguages() {
  try {
    const response = await fetch('/api/languages');
    if (!response.ok) return;

    const result = await response.json();
    if (!Array.isArray(result.languages) || result.languages.length === 0) return;

    const previousSource = sourceLanguage.value;
    const previousTarget = targetLanguage.value;
    serverLanguages = result.languages;
    sourceLanguage.replaceChildren(...serverLanguages.map(makeLanguageOption));
    sourceLanguage.value = serverLanguages.some((l) => l.code === previousSource)
      ? previousSource
      : (serverLanguages.find((l) => l.code === 'en')?.code || serverLanguages[0].code);
    updateTargetOptions(previousTarget);
    updateLanguageNames();
  } catch {
    // Keep the template's fallback languages if the server catalog is unavailable.
  }
}

// ─── Error / busy helpers ─────────────────────────────────────────────────────
function showError(message) {
  errorMessage.textContent = message;
}

function setBusy(isBusy) {
  translateButton.disabled = isBusy;
  sourceText.disabled = isBusy;
  sourceLanguage.disabled = isBusy;
  targetLanguage.disabled = isBusy || !hasSupportedTargets;
  swapButton.disabled = isBusy;
  clearButton.disabled = isBusy;
  translateButton.querySelector('.button-label').textContent = isBusy ? 'Translating…' : 'Translate';
  if (isBusy) translationStatus.textContent = 'Contacting translation service…';
}

// ─── Translation ──────────────────────────────────────────────────────────────
async function translate() {
  const text = sourceText.value.trim();
  showError('');

  if (!text) {
    showError('Enter some text before translating.');
    sourceText.focus();
    return;
  }

  if (sourceLanguage.value === targetLanguage.value) {
    showError('Choose two different languages to translate between.');
    return;
  }

  translatedText.value = '';
  copyButton.disabled = true;
  speakTranslationButton.disabled = true;
  setBusy(true);
  translationStatus.textContent = 'Contacting translation service…';

  try {
    const response = await fetch('/api/translate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        source: sourceLanguage.value,
        target: targetLanguage.value,
      }),
    });

    let result;
    try {
      result = await response.json();
    } catch {
      throw new Error('The translation service returned an invalid response.');
    }

    if (!response.ok) {
      throw new Error(result.error || 'Translation failed. Please try again.');
    }

    translatedText.value = result.translatedText;
    copyButton.disabled = !result.translatedText;
    speakTranslationButton.disabled = !result.translatedText;
    translationStatus.textContent = 'Translation complete';
  } catch (error) {
    const message = error instanceof TypeError
      ? 'Could not reach the translation service. Check your connection and API endpoint.'
      : (error instanceof Error ? error.message : 'Something went wrong. Please try again.');
    showError(message);
    translationStatus.textContent = 'Translation could not be completed';
  } finally {
    setBusy(false);
  }
}

// ─── Copy ─────────────────────────────────────────────────────────────────────
async function copyTranslation() {
  if (!translatedText.value) return;

  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(translatedText.value);
    } else {
      translatedText.focus();
      translatedText.select();
      const copied = document.execCommand('copy');
      translatedText.setSelectionRange(0, 0);
      if (!copied) throw new Error('Copy is not available in this browser.');
    }
    translationStatus.textContent = 'Copied to clipboard ✓';
  } catch {
    showError('Could not copy the translation. Select the text and copy it manually.');
  }
}

// ─── Clear ────────────────────────────────────────────────────────────────────
function clearTexts() {
  sourceText.value = '';
  translatedText.value = '';
  copyButton.disabled = true;
  speakSourceButton.disabled = true;
  speakTranslationButton.disabled = true;
  window.speechSynthesis?.cancel();
  showError('');
  translationStatus.textContent = 'Ready when you are';
  updateCharacterCount();
  sourceText.focus();
}

// ─── Swap languages ───────────────────────────────────────────────────────────
function swapLanguages() {
  const previousSource = sourceLanguage.value;
  const previousTarget = targetLanguage.value;

  if (serverLanguages) {
    const reverseSource = serverLanguages.find((l) => l.code === previousTarget);
    if (!reverseSource || !reverseSource.targets.includes(previousSource)) {
      showError('This server does not support translating this language pair in reverse.');
      return;
    }
  }

  sourceLanguage.value = previousTarget;
  if (serverLanguages) updateTargetOptions(previousSource);
  else targetLanguage.value = previousSource;
  updateLanguageNames();
  showError('');
}

// ─── Text-to-Speech ───────────────────────────────────────────────────────────
/**
 * Map LibreTranslate language codes → BCP-47 locale tags used by the
 * Web Speech API.  Falls back to the raw code when no mapping exists.
 */
const LANG_TO_BCP47 = {
  en: 'en-US',
  es: 'es-ES',
  fr: 'fr-FR',
  de: 'de-DE',
  hi: 'hi-IN',
  ta: 'ta-IN',
  ja: 'ja-JP',
  zh: 'zh-CN',
  ar: 'ar-SA',
  pt: 'pt-BR',
  ru: 'ru-RU',
  it: 'it-IT',
  ko: 'ko-KR',
  nl: 'nl-NL',
  pl: 'pl-PL',
  tr: 'tr-TR',
  vi: 'vi-VN',
  id: 'id-ID',
  uk: 'uk-UA',
};

function getLangTag(code) {
  return LANG_TO_BCP47[code] || code;
}

/**
 * Speak `text` in the given language code using the Web Speech API.
 * Returns false when TTS is unsupported.
 */
function speak(text, langCode, button) {
  if (!('speechSynthesis' in window)) return false;

  // If already speaking this button's text, stop it (toggle off).
  if (button.classList.contains('speaking')) {
    window.speechSynthesis.cancel();
    button.classList.remove('speaking');
    button.setAttribute('title', button.dataset.defaultTitle);
    return true;
  }

  // Cancel any other ongoing speech.
  window.speechSynthesis.cancel();
  document.querySelectorAll('.icon-button.speaking').forEach((b) => {
    b.classList.remove('speaking');
    b.setAttribute('title', b.dataset.defaultTitle);
  });

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = getLangTag(langCode);

  // Try to find a voice matching the locale.
  const voices = window.speechSynthesis.getVoices();
  const tag = getLangTag(langCode).toLowerCase();
  const match = voices.find((v) => v.lang.toLowerCase().startsWith(tag.slice(0, 2)));
  if (match) utterance.voice = match;

  utterance.onstart = () => {
    button.classList.add('speaking');
    button.setAttribute('title', 'Stop speaking');
  };
  utterance.onend = utterance.onerror = () => {
    button.classList.remove('speaking');
    button.setAttribute('title', button.dataset.defaultTitle);
  };

  window.speechSynthesis.speak(utterance);
  return true;
}

function speakSource() {
  const text = sourceText.value.trim();
  if (!text) { showError('Type some text first to listen to it.'); return; }
  const supported = speak(text, sourceLanguage.value, speakSourceButton);
  if (!supported) showError('Text-to-speech is not supported in your browser.');
}

function speakTranslation() {
  const text = translatedText.value.trim();
  if (!text) return;
  const supported = speak(text, targetLanguage.value, speakTranslationButton);
  if (!supported) showError('Text-to-speech is not supported in your browser.');
}

// Hide TTS buttons entirely when the browser has no speech support.
if (!('speechSynthesis' in window)) {
  speakSourceButton.style.display = 'none';
  speakTranslationButton.style.display = 'none';
} else {
  // Store default titles for the toggle logic.
  speakSourceButton.dataset.defaultTitle = speakSourceButton.title;
  speakTranslationButton.dataset.defaultTitle = speakTranslationButton.title;
}

// ─── Event listeners ──────────────────────────────────────────────────────────
sourceText.addEventListener('input', () => {
  updateCharacterCount();
  if (errorMessage.textContent) showError('');
  speakSourceButton.disabled = !sourceText.value.trim();
});

sourceLanguage.addEventListener('change', () => {
  updateTargetOptions();
  updateLanguageNames();
});

targetLanguage.addEventListener('change', updateLanguageNames);

translateButton.addEventListener('click', translate);
sourceText.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') translate();
});

swapButton.addEventListener('click', swapLanguages);
clearButton.addEventListener('click', clearTexts);
copyButton.addEventListener('click', copyTranslation);
speakSourceButton.addEventListener('click', speakSource);
speakTranslationButton.addEventListener('click', speakTranslation);

// ─── Init ─────────────────────────────────────────────────────────────────────
updateLanguageNames();
updateCharacterCount();
loadServerLanguages();
