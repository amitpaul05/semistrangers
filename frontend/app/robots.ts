import type { MetadataRoute } from "next";

import { SITE } from "@/lib/site";

export default function robots(): MetadataRoute.Robots {
  return {
    // The rest of /backend/ stays open: Google runs the page, and the page needs the API.
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/backend/admin/", "/backend/api/docs/", "/backend/api/schema/"],
    },
    sitemap: `${SITE.url}/sitemap.xml`,
  };
}
