/**
 * Web links inside a row's Notes (staff ask, 12-02: Wayfair puts the product page in the notes). Only http(s) links,
 * each once, in the order they appear; punctuation that ends a sentence is not part of the link.
 */
const URL_RE = /https?:\/\/[^\s<>"'`]+/gi;
const TRAILING = /[.,;:!?)\]}>]+$/;

export function linksIn(text: string): string[] {
  const out: string[] = [];
  for (const raw of (text || '').match(URL_RE) ?? []) {
    const url = raw.replace(TRAILING, '');
    try {
      const parsed = new URL(url);
      if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') continue;
    } catch {
      continue;
    }
    if (!out.includes(url)) out.push(url);
  }
  return out;
}

/** A short name for the link: the site, without "www." ("wayfair.com"). */
export function linkSite(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./i, '');
  } catch {
    return url;
  }
}
