/** The grey "not editable" chips of the rich-text editor (saved table / PDF / gallery, a file or table just added): a
 *  `<div data-preserved-block | data-new-document | data-new-block ...>label</div>` with no div inside. They are not
 *  text, so they must not go to the machine translator: it would translate the label and drag the (long, base64)
 *  attributes along. Which blocks a page has is decided by the Uzbek tab alone, so ru/en need no chips. */
const CHIP_RE = /<div\b[^>]*\bdata-(?:preserved-block|new-document|new-block)\b[^>]*>[^<]*<\/div>/gi;

export function withoutChips(html: string): string {
  return html.replace(CHIP_RE, "");
}

export function isBlankHtml(html: string | null | undefined): boolean {
  return !(html ?? "").replace(/<[^>]*>/g, "").replace(/&nbsp;/g, " ").trim();
}
