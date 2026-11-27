import { getCollection } from "astro:content";
import { toFumadocsSource } from "@fumadocs/astro/source";
import { createPress, recommendedPreset } from "@fumapress/astro/config";
import { linkValidationPlugin } from "@fumapress/astro/plugins/link-validation";
import { zhTW } from "@fumapress/language/zh-tw";
import { defineI18n } from "fumadocs-core/i18n";

const i18n = defineI18n({
  languages: ["zh-TW", "en"],
  defaultLanguage: "zh-TW",
  hideLocale: "default-locale",
});

export default createPress(
  toFumadocsSource(await getCollection("docs"), await getCollection("meta")),
  { i18n },
).plugins(linkValidationPlugin()).config({
  preset: recommendedPreset({ ogImage: false }),
  site: { name: "cwa" },
  ui: {
    translations: i18n.translations().preset("zh-TW", zhTW()).add({
      "zh-TW": { displayName: "繁體中文" },
      en: { displayName: "English" },
    }),
  },
});
