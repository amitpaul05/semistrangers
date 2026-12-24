import type { Metadata } from "next";

import { type InfoPath, INFO_PAGES, SITE } from "./site";

export function pageMetadata(path: InfoPath): Metadata {
  const { title, description } = INFO_PAGES[path];
  const fullTitle = `${title} | ${SITE.name}`;
  return {
    title: fullTitle,
    description,
    alternates: { canonical: path },
    // A page replaces the whole block of the layout, including its image.
    openGraph: {
      type: "website",
      siteName: SITE.name,
      title: fullTitle,
      description,
      url: path,
      images: { url: "/opengraph-image.png", width: 1200, height: 630 },
    },
  };
}
