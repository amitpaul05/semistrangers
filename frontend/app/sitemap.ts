import type { MetadataRoute } from "next";

import { INFO_PATHS, SITE } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", ...INFO_PATHS].map((path) => ({ url: `${SITE.url}${path}` }));
}
