// Authored text layer (fase 2 de indexacao, 22/12/2026). Each page that has a JSON file in data/local/ gets its
// own written body; a page without one keeps the old template exactly. The JSON files are compiled into
// lib/local-pages.generated.ts by scripts/conteudo/gera_local.py, which refuses to write if the fact lock
// (scripts/conteudo/trava.py) or the similarity gate (scripts/conteudo/semelhanca.py) fails.
import { CITY_SERVICE_PAGES, HUB_PAGES, SERVICE_PAGES, UPDATED } from "./local-pages.generated";

export type LocalSection = { heading: string; paragraphs: string[] };
export type LocalFaq = { q: string; a: string };
export type LocalPage = {
  meta: string;
  answer: string;
  sections: LocalSection[];
  faqs: LocalFaq[];
  sources: string;
  updated: string;
};

export function cityServicePage(city: string, service: string): LocalPage | undefined {
  return CITY_SERVICE_PAGES[`${service}/${city}`];
}

export function hubPage(city: string): LocalPage | undefined {
  return HUB_PAGES[city];
}

export function servicePage(service: string): LocalPage | undefined {
  return SERVICE_PAGES[service];
}

export { UPDATED };
