import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "lenis/dist/lenis.css";
/* The plain pages' type, after deshaw.com's Apercu + Utopia: DM Sans and DM Mono
   stand in for Apercu and Apercu Mono, and Heuristica is Utopia's open-licensed
   twin. All OFL, self-hosted from the bundle (no Google Fonts request); each file
   loads only when a page uses it. */
import "@fontsource-variable/dm-sans";
import "@fontsource/dm-mono/400.css";
import "@fontsource/heuristica/400.css";
import "@fontsource/heuristica/400-italic.css";
import "./index.css";
import App from "./App";
import { LenisGsapProvider } from "./providers/LenisGsapProvider";

createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <LenisGsapProvider>
      <App />
    </LenisGsapProvider>
  </BrowserRouter>,
);
