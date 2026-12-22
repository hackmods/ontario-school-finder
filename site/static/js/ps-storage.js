export const STORAGE_KEY = "osf-ps-saved-v1";
export const VERSION = 1;
const KEY_PATTERN = /^(approval|institution|field|intake|degree):.+$/;

export function readSaved() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw === null) return [];
  const value = JSON.parse(raw);
  if (value?.version !== VERSION || !Array.isArray(value.items)) throw new Error("Invalid shortlist");
  const unique = new Map();
  for (const item of value.items) {
    if (item && typeof item.label === "string" && item.label && typeof item.key === "string" && KEY_PATTERN.test(item.key)) {
      unique.set(item.key, { key: item.key, label: item.label });
    }
  }
  return [...unique.values()];
}
