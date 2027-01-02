import { serializeJsonLd, type JsonLdObject } from "@/lib/jsonld";

/** Emits one application/ld+json script tag for search engines and dataset indexers. */
export function JsonLd({ data }: { data: JsonLdObject }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: serializeJsonLd(data) }} />;
}
