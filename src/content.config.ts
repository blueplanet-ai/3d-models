import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { categories } from './site.config';

const vec3 = z.tuple([z.number(), z.number(), z.number()]);
const view = z.object({ position: vec3, target: vec3 });

// One exhibit per folder: models/<slug>/exhibit.md. The folder name is the page's URL.
const models = defineCollection({
  loader: glob({
    pattern: ['*/exhibit.md', '!_*/**'],
    base: './models',
    generateId: ({ entry }) => entry.split('/')[0],
  }),
  schema: z.object({
    title: z.string(),
    category: z.enum(Object.keys(categories) as [string, ...string[]]),
    // published: has a page. workshop: being built. planned: on the list.
    status: z.enum(['published', 'workshop', 'planned']),
    year: z.string(), // shown as written, e.g. "1933–1937" or "c. 2560 BC"
    sortYear: z.number(), // places the model on the Through time line; negative for BC
    place: z.string().optional(),
    summary: z.string(),
    card: z.string().optional(), // image file in renders/, for the home page card
    hero: z.string().optional(), // image file in renders/, for the exhibit header and share previews
    model: z.string().optional(), // GLB file name in web/
    timeline: z.boolean().default(false), // uses timeline.json for the Timeline mode
    scale: z.string().optional(),
    environment: z.enum(['studio', 'bay']).default('studio'),
    cutAxis: z.enum(['x', 'y', 'z']).optional(), // the Cutaway slider moves along this axis; default: the model's thinner horizontal axis
    view: view.optional(), // starting camera
    hide: z.array(z.string()).default([]), // object-name prefixes hidden outside Timeline mode
    insideHide: z.array(z.string()).default([]), // also hidden in Inside mode
    specs: z.array(z.object({ label: z.string(), value: z.string() })).default([]),
    facts: z.array(z.string()).default([]),
    parts: z
      .array(
        z.object({
          name: z.string(),
          note: z.string().optional(),
          match: z.array(z.string()), // object-name prefixes that make up this part
        }),
      )
      .default([]),
    hotspots: z
      .array(z.object({ label: z.string(), text: z.string(), object: z.string() }))
      .default([]),
    sources: z.array(z.object({ title: z.string(), url: z.string().url() })).default([]),
    downloads: z.boolean().default(true),
  }),
});

export const collections = { models };
