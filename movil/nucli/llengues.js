// Home languages, by their own name (endonym): a newcomer child finds theirs without reading Catalan.
export const LLENGUES = [
  { codi: "es", nom: "Español" }, { codi: "en", nom: "English" }, { codi: "fr", nom: "Français" },
  { codi: "ar", nom: "العربية", dir: "rtl" }, { codi: "ur", nom: "اردو", dir: "rtl" }, { codi: "uk", nom: "Українська" },
  { codi: "ru", nom: "Русский" }, { codi: "ro", nom: "Română" }, { codi: "pt", nom: "Português" },
  { codi: "zh", nom: "中文" }, { codi: "am", nom: "አማርኛ" },
];
export const nomLlengua = (codi) => LLENGUES.find((l) => l.codi === codi)?.nom || codi;
