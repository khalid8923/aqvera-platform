"use client";

import { useEffect } from "react";
import { getStoredLanguage } from "@/lib/translations";

export function LangDirection() {
  useEffect(() => {
    const lang = getStoredLanguage();
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, []);
  return null;
}
