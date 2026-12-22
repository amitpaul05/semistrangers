"use client";

import { useEffect } from "react";

/**
 * Keeps the app exactly as tall as the visible area. iOS slides the page up behind the
 * keyboard instead of resizing it, which would push the header off the screen.
 */
export function useViewportFit(): void {
  useEffect(() => {
    const viewport = window.visualViewport;
    if (!viewport) return;

    const fit = () => {
      const { style } = document.documentElement;
      style.setProperty("--app-height", `${viewport.height}px`);
      style.setProperty("--app-offset", `${viewport.offsetTop}px`);
    };
    fit();
    viewport.addEventListener("resize", fit);
    viewport.addEventListener("scroll", fit);
    return () => {
      viewport.removeEventListener("resize", fit);
      viewport.removeEventListener("scroll", fit);
    };
  }, []);
}
