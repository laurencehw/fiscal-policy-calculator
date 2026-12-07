const FALLBACK_SITE_URL = "https://fiscal.lwilsesamson.com";

/** The author's site. Linked from the footer. */
export const AUTHOR_URL = "https://lwilsesamson.com/";

/** The address already printed on About. No street address is published. */
export const CONTACT_EMAIL = "laurence@lwilsesamson.com";

/** The repository: methods, code and every published figure the model is checked against. */
export const REPO_URL = "https://github.com/laurencehw/fiscal-policy-calculator";

/** Absolute site origin, with no trailing slash. */
export function siteUrl(): string {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  return (configured || FALLBACK_SITE_URL).replace(/\/+$/, "");
}

export const POSITIONING_ONE_SENTENCE =
  "An open, benchmark-audited workbench for U.S. budget scoring: the arithmetic behind each ten-year estimate, beside the published scores it is checked against.";

export const HOME_HEADLINE = "Transparent budget scoring, checked against published estimates";

export const SITE_DESCRIPTION = POSITIONING_ONE_SENTENCE;
