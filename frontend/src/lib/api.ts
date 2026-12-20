/** Base URL of the GraniteRegulate API. Set VITE_API_URL at build time to deploy. */
export const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

/** File kinds the backend accepts: decided by extension first, then MIME type. */
const EXTENSIONS = [".csv", ".pdf", ".txt", ".wav", ".mp3"];
const MIME_TYPES = [
  "text/csv",
  "application/csv",
  "application/vnd.ms-excel",
  "application/pdf",
  "text/plain",
  "audio/wav",
  "audio/x-wav",
  "audio/wave",
  "audio/vnd.wave",
  "audio/mpeg",
  "audio/mp3",
];

export const ACCEPT_ATTRIBUTE = [...EXTENSIONS, ...MIME_TYPES].join(",");

export function isSupportedFile(file: { name: string; type: string }): boolean {
  const name = file.name.toLowerCase();
  return EXTENSIONS.some((ext) => name.endsWith(ext)) || MIME_TYPES.includes(file.type);
}
