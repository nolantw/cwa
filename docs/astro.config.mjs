// @ts-check
import { defineConfig } from "astro/config";
import tailwindcss from "@tailwindcss/vite";
import press from "@fumapress/astro";

export default defineConfig({
  site: "https://nolantw.github.io",
  base: "/cwa",
  trailingSlash: "always",
  integrations: [press({ collections: { docs: { dir: "content" } } })],
  vite: { plugins: [tailwindcss()] },
});
