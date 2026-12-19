// Migrate only our known settings. Leave unrelated browser storage alone.
function migratePreferences(storage) {
  const fixed = ['benchlm_theme', 'benchlm_reserve', 'benchlm_routing'];
  for (let i = storage.length - 1; i >= 0; i--) {
    const key = storage.key(i);
    if (key.startsWith('benchlm.updateCheck.')) fixed.push(key);
  }
  for (const key of fixed) {
    const previous = storage.getItem(key);
    if (previous === null) continue;
    const current = key.replace(/^benchlm/, 'vulcaris');
    if (storage.getItem(current) === null) storage.setItem(current, previous);
    storage.removeItem(key);
  }
}
migratePreferences(localStorage);
