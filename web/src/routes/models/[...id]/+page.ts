import { error } from "@sveltejs/kit";
import { P, modelById } from "#lib/data.ts";
import type { EntryGenerator, PageLoad } from "./$types";

// One static page per model in the export.
export const entries: EntryGenerator = () => P.models.map((m) => ({ id: m.id }));

export const load: PageLoad = ({ params }) => {
  // with trailingSlash = "always" the rest parameter keeps the final "/"
  const id = params.id.replace(/\/+$/, "");
  const model = modelById(id);
  if (!model) error(404, `No model with id "${id}" in this build.`);
  return { id: model.id };
};
